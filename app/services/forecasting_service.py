from app.utils.logging import logging
from toto.model.toto import Toto
from toto.inference.forecaster import TotoForecaster
from app.config import MODEL_NAME, DEVICE
import pandas as pd
from toto.data.util.dataset import MaskedTimeseries
import torch
logging.info("toto model inferece started")


class TotoForecastingPipeline:
    
    def __init__(self, model_name="Datadog/Toto-Open-Base-1.0", device="cpu"):
        self.model_name = model_name
        self.device = device
        self.forecaster = None

    def load_forecaster(self):
        if self.forecaster is None:
            model = Toto.from_pretrained(self.model_name).to(self.device)
            model.compile()
            self.forecaster = TotoForecaster(model.model)
        return self.forecaster

    
    def build_wide_dataframe(self, records, id_cols, metric_col='metric'):
        df = pd.json_normalize(records, sep='_') if isinstance(records, list) else records.copy()
        df['date'] = pd.to_datetime(df['date'])
        df['timestamp_seconds'] = (
        df['date'] - pd.Timestamp("1970-01-01")
        ) // pd.Timedelta('1s')

        full_id = id_cols + [metric_col]
        df['series_id'] = df[full_id].astype(str).agg('_'.join, axis=1)
        df['series_id'] = df['series_id'].str.replace(r'[\/]', '_', regex=True)
        df = df.drop_duplicates(subset=['date', 'series_id'])
        wide_df = df.pivot(index='date', columns='series_id', values='value').sort_index()

        # wide_df['timestamp_seconds'] = ((wide_df.index - pd.Timestamp("1970-01-01")) // pd.Timedelta('1s'))

        return wide_df

    def prepare_tensors(self, wide_df, interval_secs, id_cols):
        timestamps = pd.Series(wide_df.index, dtype='datetime64[ns]')
        series_ids = list(wide_df.columns)
        context = torch.tensor(wide_df.to_numpy().T, dtype=torch.float32, device=self.device)
        n_variates = context.shape[0]
        ts_seconds = torch.from_numpy(((timestamps - pd.Timestamp("1970-01-01")) // pd.Timedelta('1s')).to_numpy()) \
                        .expand((n_variates, -1)).to(self.device)
        time_interval = torch.full((n_variates,), interval_secs, device=self.device)
        entity_keys = ["_".join(sid.split('_')[:len(id_cols)]) for sid in series_ids]
        entity_map = {k: i for i, k in enumerate(sorted(set(entity_keys)))}
        id_mask = torch.tensor([entity_map[k] for k in entity_keys], dtype=torch.long, device=self.device) \
                     .view(n_variates, 1).expand_as(context)


        inputs = MaskedTimeseries(
            series=context,
            # The padding mask should be the same shape as the input series.
            # It should be 0 to indicate padding and 1 to indicate valid values.
            padding_mask=~torch.isnan(context),
            # The ID mask is used for packing unrelated time series along the Variate dimension.
            # This is used in training, and can also be useful for large-scale batch inference in order to
            # process time series of different numbers of variates using batches of a fixed shape.
            # The ID mask controls the channel-wise attention; variates with different IDs cannot attend to each other.
            # If you're not using packing, just set this to zeros.
            id_mask=id_mask,
            # As mentioned above, these timestamp features are not currently used by the model;
            # however, they are reserved for future releases.
            timestamp_seconds=ts_seconds,
            time_interval_seconds=time_interval,
        )
        return timestamps, time_interval.squeeze().tolist(), inputs


    def run_forecast(self, masked_ts, prediction_length):
        forecaster = self.load_forecaster()
        forecast = forecaster.forecast(
            masked_ts,
            # We can set any number of timesteps into the future that we'd like to forecast. Because Toto is an autoregressive model,
            # the inference time will be longer for longer forecasts.
            prediction_length=prediction_length,
            # TOTOForecaster draws samples from a predicted parametric distribution. The more samples, the more stable and accurate the prediction.
            # This is especially important if you care about accurate prediction intervals in the tails.
            # Toto's evaluations were performed using 256 samples. Set this according to your compute budget.
            num_samples= 256,
            # TOTOForecaster also handles batching the samples in order to control memory usage.
            # Set samples_per_batch as high as you can without getting OOMs for maximum performance.
            # If you're doing batch inference, the effective batch size sent to the model is (batch_size x samples_per_batch).
            # In this notebook, we're doing unbatched inference, so the effective batch size is samples_per_batch.
            samples_per_batch=256,
            # KV cache should significantly speed up inference, and in most cases should reduce memory usage too.
            use_kv_cache= True
        )
        
        
        return {
            "median": forecast.median.cpu().numpy().squeeze().tolist(),
            "lower": forecast.quantile(0.01).cpu().numpy().squeeze().tolist(),
            "upper": forecast.quantile(0.99).cpu().numpy().squeeze().tolist()
        }

    def run(self, records, id_cols, interval_secs, context_length, prediction_length):
        wide_df = self.build_wide_dataframe(records, id_cols)
        timestamps,ts ,masked_ts = self.prepare_tensors(wide_df, interval_secs, id_cols)
        forecast = self.run_forecast(masked_ts, prediction_length)
        return {
            **forecast,
            "timestamps": timestamps.iloc[-1].isoformat(),
            "timeinterval": ts
        }
        
        
    



#TODO: here please load the model name and the device from the config or the env file
# class TotoInference:
#     """
#     Class to handle Toto model inference.

#     Attributes:
#         model_name (str): The name of the pre-trained model.
#         device (str): The device to run the model on ('cpu' or 'cuda').
#         model (Toto): The loaded Toto model.
#         forecaster (TotoForecaster): The forecaster object for making predictions.

#     Methods:
#         load_model(): Loads the pre-trained Toto model.
#         forecast(data): Generates forecasts based on the provided data.
#     """
    
#     def __init__(self, model: str = MODEL_NAME, device: str = DEVICE):
#         """
#         Initialize the forecasting model
        
#         Args:
#             mode_name: str = models name that 
#             device: str = device name like cpu or gpu
#         """
        
#         self.mode_name = model
#         self.device = device
#         self.model = self.load_model(self.mode_name)
#         self.forecaster = TotoForecaster(self.model)
#         logging.info("model and forecaster loaded successfully")
        
        
#     def load_model(self, model_name: str):
#         """
#         loads the pretrained toto model
        
#         Args:
#             model_name: str =  the name of the pre trained model to load
#         """
        
#         try:
#             model = Toto.from_pretrained(model_name)
#             model.to(self.device)
#             return model
        
#         except Exception as e:
#             logging.error(f"Model loading failed: {e}")
#             raise
    
#     def forecast(self, data):
#         """
#         Here we run the model with the data to get the forecasted value
        
#         Args:
#             data: (inputs, forecasting lenght, num of samples required) 
#         """
#         try:
#             forecast = self.forecaster.forecast(data)
        
#             return forecast
        
#         except Exception as e:
#             logging.error(e)
#             raise