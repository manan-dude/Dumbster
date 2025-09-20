"""
Storage & Security Layer - implements the purple box in the diagram.
Handles BigQuery Analytics, Firebase Real-time, Cloud Storage, and Security Layer.
"""
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json
import uuid

from google.cloud import bigquery
from google.cloud import storage
from google.cloud import firestore
import firebase_admin
from firebase_admin import credentials, firestore as firestore_admin

from ..core.config import settings
from ..core.logging_config import get_logger
from ..models.startup import StartupEvaluation

logger = get_logger(__name__)

class StorageSecurityLayer:
    """
    Storage & Security Layer implementing the purple layer from architecture diagram.
    Handles data persistence, analytics, and security.
    """

    def __init__(self):
        """Initialize all storage and security services."""
        # BigQuery client
        self.bigquery_client = bigquery.Client(project=settings.GOOGLE_CLOUD_PROJECT)

        # Cloud Storage client  
        self.storage_client = storage.Client(project=settings.GOOGLE_CLOUD_PROJECT)
        self.bucket_name = f"{settings.GOOGLE_CLOUD_PROJECT}-startup-evaluations"

        # Initialize Firebase Admin if not already done
        try:
            firebase_admin.get_app()
        except ValueError:
            # App not initialized, so initialize it
            cred = credentials.Certificate({
                "type": "service_account",
                "project_id": settings.FIREBASE_PROJECT_ID,
                "private_key_id": settings.FIREBASE_PRIVATE_KEY_ID,
                "private_key": settings.FIREBASE_PRIVATE_KEY.replace('\\n', '\n'),
                "client_email": settings.FIREBASE_CLIENT_EMAIL,
                "client_id": settings.FIREBASE_CLIENT_ID,
            })
            firebase_admin.initialize_app(cred)

        # Firestore client
        self.firestore_client = firestore.Client()

        self._ensure_infrastructure_exists()
        logger.info("Storage & Security Layer initialized")

    def _ensure_infrastructure_exists(self):
        """Ensure BigQuery datasets and Cloud Storage buckets exist."""
        try:
            # Create BigQuery dataset if it doesn't exist
            dataset_id = f"{settings.GOOGLE_CLOUD_PROJECT}.{settings.BIGQUERY_DATASET}"
            try:
                self.bigquery_client.get_dataset(dataset_id)
            except:
                dataset = bigquery.Dataset(dataset_id)
                dataset.location = "US"
                self.bigquery_client.create_dataset(dataset)
                logger.info("Created BigQuery dataset", dataset_id=dataset_id)

            # Create Cloud Storage bucket if it doesn't exist
            try:
                bucket = self.storage_client.bucket(self.bucket_name)
                bucket.reload()
            except:
                bucket = self.storage_client.create_bucket(self.bucket_name)
                logger.info("Created Cloud Storage bucket", bucket=self.bucket_name)

        except Exception as e:
            logger.warning("Failed to ensure infrastructure", error=str(e))

    async def store_evaluation_result(self, evaluation: StartupEvaluation) -> str:
        """
        Store complete evaluation result across all storage systems.

        Args:
            evaluation: Complete startup evaluation result

        Returns:
            Storage reference ID
        """
        logger.info("Storing evaluation result", 
                   evaluation_id=evaluation.evaluation_id,
                   company=evaluation.company_data.company_name)

        storage_tasks = await asyncio.gather(
            self._store_to_firestore(evaluation),
            self._store_to_bigquery(evaluation),
            self._store_to_cloud_storage(evaluation),
            return_exceptions=True
        )

        success_count = sum(1 for task in storage_tasks if not isinstance(task, Exception))

        logger.info("Evaluation stored", 
                   success_count=success_count,
                   total_storage_systems=3)

        return evaluation.evaluation_id

    async def _store_to_firestore(self, evaluation: StartupEvaluation) -> str:
        """Store evaluation to Firestore for real-time access."""
        try:
            # Convert to Firestore-compatible format
            doc_data = {
                "evaluation_id": evaluation.evaluation_id,
                "company_name": evaluation.company_data.company_name,
                "industry": evaluation.company_data.industry.value,
                "funding_stage": evaluation.company_data.funding_stage.value,
                "recommendation": evaluation.recommendation.recommendation,
                "confidence_score": evaluation.recommendation.confidence_score,
                "composite_score": evaluation.recommendation.composite_score,
                "overall_risk_score": evaluation.risk_assessment.overall_risk_score,
                "processing_time": evaluation.processing_time_seconds,
                "evaluation_timestamp": evaluation.evaluation_timestamp,

                # Summary metrics for dashboard
                "key_metrics": {
                    "annual_revenue": evaluation.company_data.financial_metrics.get("annual_revenue", 0),
                    "growth_rate": evaluation.company_data.financial_metrics.get("growth_rate_percent", 0),
                    "employees_count": evaluation.company_data.financial_metrics.get("employees_count", 0),
                    "revenue_multiple": evaluation.benchmarking.financial_multiples.get("revenue_multiple", 0)
                },

                # Risk breakdown
                "risk_breakdown": evaluation.risk_assessment.risk_breakdown,

                # Red flags count
                "red_flags_count": len(evaluation.risk_assessment.red_flags),

                # Metadata
                "created_at": firestore.SERVER_TIMESTAMP,
                "status": "completed"
            }

            # Store in Firestore
            doc_ref = self.firestore_client.collection('evaluations').document(evaluation.evaluation_id)
            doc_ref.set(doc_data)

            logger.info("Stored to Firestore", evaluation_id=evaluation.evaluation_id)
            return "firestore_success"

        except Exception as e:
            logger.error("Firestore storage failed", error=str(e))
            raise

    async def _store_to_bigquery(self, evaluation: StartupEvaluation) -> str:
        """Store evaluation to BigQuery for analytics."""
        try:
            table_id = f"{settings.GOOGLE_CLOUD_PROJECT}.{settings.BIGQUERY_DATASET}.evaluations"

            # Prepare row data for BigQuery
            row_data = {
                "evaluation_id": evaluation.evaluation_id,
                "company_name": evaluation.company_data.company_name,
                "industry": evaluation.company_data.industry.value,
                "funding_stage": evaluation.company_data.funding_stage.value,
                "evaluation_timestamp": evaluation.evaluation_timestamp.isoformat(),

                # Financial metrics
                "annual_revenue": float(evaluation.company_data.financial_metrics.get("annual_revenue", 0)),
                "growth_rate_percent": float(evaluation.company_data.financial_metrics.get("growth_rate_percent", 0)),
                "gross_margin_percent": float(evaluation.company_data.financial_metrics.get("gross_margin_percent", 0)),
                "burn_rate_monthly": float(evaluation.company_data.financial_metrics.get("burn_rate_monthly", 0)),
                "employees_count": int(evaluation.company_data.financial_metrics.get("employees_count", 0)),

                # Benchmarking
                "revenue_multiple": float(evaluation.benchmarking.financial_multiples.get("revenue_multiple", 0)),
                "industry_avg_multiple": float(evaluation.benchmarking.financial_multiples.get("industry_avg_multiple", 0)),

                # Risk assessment
                "overall_risk_score": float(evaluation.risk_assessment.overall_risk_score),
                "team_risk": float(evaluation.risk_assessment.risk_breakdown.get("team_risk", 0)),
                "market_risk": float(evaluation.risk_assessment.risk_breakdown.get("market_risk", 0)),
                "financial_risk": float(evaluation.risk_assessment.risk_breakdown.get("financial_risk", 0)),
                "product_risk": float(evaluation.risk_assessment.risk_breakdown.get("product_risk", 0)),
                "regulatory_risk": float(evaluation.risk_assessment.risk_breakdown.get("regulatory_risk", 0)),
                "red_flags_count": len(evaluation.risk_assessment.red_flags),

                # Recommendation
                "recommendation": evaluation.recommendation.recommendation,
                "confidence_score": evaluation.recommendation.confidence_score,
                "composite_score": float(evaluation.recommendation.composite_score),

                # Processing metadata
                "processing_time_seconds": float(evaluation.processing_time_seconds),
                "model_versions": json.dumps(evaluation.model_versions)
            }

            # Insert row
            table = self.bigquery_client.get_table(table_id)
            errors = self.bigquery_client.insert_rows_json(table, [row_data])

            if errors:
                logger.error("BigQuery insert errors", errors=errors)
                raise Exception(f"BigQuery insert failed: {errors}")

            logger.info("Stored to BigQuery", evaluation_id=evaluation.evaluation_id)
            return "bigquery_success"

        except Exception as e:
            logger.error("BigQuery storage failed", error=str(e))
            raise

    async def _store_to_cloud_storage(self, evaluation: StartupEvaluation) -> str:
        """Store complete evaluation as JSON in Cloud Storage."""
        try:
            bucket = self.storage_client.bucket(self.bucket_name)

            # Create blob name with timestamp
            timestamp = evaluation.evaluation_timestamp.strftime("%Y/%m/%d")
            blob_name = f"evaluations/{timestamp}/{evaluation.evaluation_id}.json"

            blob = bucket.blob(blob_name)

            # Convert to JSON (with custom serialization)
            evaluation_dict = evaluation.dict()

            # Upload to Cloud Storage
            blob.upload_from_string(
                json.dumps(evaluation_dict, indent=2, default=str),
                content_type='application/json'
            )

            logger.info("Stored to Cloud Storage", 
                       evaluation_id=evaluation.evaluation_id,
                       blob_name=blob_name)
            return "storage_success"

        except Exception as e:
            logger.error("Cloud Storage failed", error=str(e))
            raise

    async def retrieve_evaluation(self, evaluation_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve evaluation from Firestore."""
        try:
            doc_ref = self.firestore_client.collection('evaluations').document(evaluation_id)
            doc = doc_ref.get()

            if doc.exists:
                return doc.to_dict()
            return None

        except Exception as e:
            logger.error("Failed to retrieve evaluation", error=str(e))
            return None

    async def get_recent_evaluations(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent evaluations from Firestore."""
        try:
            evaluations_ref = self.firestore_client.collection('evaluations')
            query = evaluations_ref.order_by('evaluation_timestamp', direction=firestore.Query.DESCENDING).limit(limit)

            docs = query.stream()
            return [doc.to_dict() for doc in docs]

        except Exception as e:
            logger.error("Failed to retrieve recent evaluations", error=str(e))
            return []

    async def get_industry_analytics(self, industry: str, days: int = 90) -> Dict[str, Any]:
        """Get industry analytics from BigQuery."""
        try:
            query = f"""
            SELECT 
                COUNT(*) as total_evaluations,
                AVG(composite_score) as avg_composite_score,
                AVG(overall_risk_score) as avg_risk_score,
                AVG(annual_revenue) as avg_revenue,
                AVG(growth_rate_percent) as avg_growth_rate,
                COUNT(CASE WHEN recommendation = 'STRONG_BUY' THEN 1 END) as strong_buy_count,
                COUNT(CASE WHEN recommendation = 'BUY' THEN 1 END) as buy_count,
                COUNT(CASE WHEN recommendation = 'PASS' THEN 1 END) as pass_count
            FROM `{settings.GOOGLE_CLOUD_PROJECT}.{settings.BIGQUERY_DATASET}.evaluations`
            WHERE industry = @industry
            AND evaluation_timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL @days DAY)
            """

            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("industry", "STRING", industry),
                    bigquery.ScalarQueryParameter("days", "INT64", days)
                ]
            )

            query_job = self.bigquery_client.query(query, job_config=job_config)
            results = query_job.result()

            for row in results:
                return dict(row)

            return {}

        except Exception as e:
            logger.error("BigQuery analytics failed", error=str(e))
            return {}
