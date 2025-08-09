from fastapi import APIRouter
from app.api.schemas import ForecastingRequest
from app.services.clickhouse_service import ClickHouseService
from app.api.queries import APM_QUERY_TEMPLATE
from app.utils.helper import calculate_end_time
from datetime import datetime
from app.services.forecasting_service import TotoForecastingPipeline



router = APIRouter()
clickhouse_service = ClickHouseService()
forecaster = TotoForecastingPipeline()

@router.post("/forecast")
async def forecast(req: ForecastingRequest):
    service_name = req.service_name.lower() 
   
    if service_name == 'apm':
        end_date = calculate_end_time(req.start_time, req.interval_seconds, req.context_length)
        query = APM_QUERY_TEMPLATE.substitute(
            interval_seconds=req.interval_seconds,
            txn_select='',
            metric=req.metric_name,
            account_id=req.account_id,
            start_date= datetime.fromisoformat(req.start_time).strftime('%Y-%m-%d %H:%M:%S'),
            end_date=end_date,
            txn_group_by=''
        )
        data = clickhouse_service.query(query)
        
        forecasted_data = forecaster.run(
            records=data,
            id_cols=['accountId', 'appId'],  # or from req if variable
            interval_secs=int(req.interval_seconds),  # seconds
            context_length=req.context_length,
            prediction_length=req.prediction_length,
            
            )
        # print(forecasted_data)
    return forecasted_data
    