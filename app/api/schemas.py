from pydantic import BaseModel
from typing import List

class ForecastingRequest(BaseModel):
    account_id: str
    metric_name: str
    service_name: str
    start_time: str        
    interval_seconds: int             
    context_length: int      
    prediction_length: int  