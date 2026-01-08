"""Model management endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict
from ...core.dependencies import get_lightfm_service
from ...schemas import ModelEvaluationResponse
from ...lightfm_service import LightFMRecommendationService

router = APIRouter(prefix="/model", tags=["Model Management"])


@router.get("/info", response_model=Dict)
async def model_info(
    service: LightFMRecommendationService = Depends(get_lightfm_service)
):
    """
    Get detailed model information
    """
    try:
        info = service.get_model_info()
        return info
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting model info: {str(e)}")


@router.get("/evaluate", response_model=ModelEvaluationResponse)
async def evaluate_model(
    service: LightFMRecommendationService = Depends(get_lightfm_service)
):
    """
    Evaluate model performance
    Note: Evaluation metrics are stored in model metadata from training
    """
    try:
        if not service.is_ready():
            raise HTTPException(status_code=503, detail="Model not ready for evaluation")
        
        # Get metrics from model metadata
        metrics = service.metadata.get('metrics', {})
        
        if not metrics:
            raise HTTPException(status_code=404, detail="No evaluation metrics available")
        
        # Calculate F1 score if not present
        precision = metrics.get('precision_at_10', 0)
        recall = metrics.get('recall_at_10', 0)
        
        if precision + recall > 0:
            f1 = 2 * (precision * recall) / (precision + recall)
        else:
            f1 = 0
        
        return ModelEvaluationResponse(
            precision=precision,
            recall=recall,
            f1_score=f1,
            message=f"Evaluation complete. F1: {f1:.4f}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error evaluating model: {str(e)}")
