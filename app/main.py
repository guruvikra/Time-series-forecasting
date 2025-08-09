from fastapi import FastAPI
from app.api.v1.endpoints.forecast import router as forecast_router
# import uvicorn

app = FastAPI()
app.include_router(forecast_router, prefix="/api/v1")



# if __name__== '__main__':
#     uvicorn.run('main:app', host='0.0.0.0', port=8000, reload=True)