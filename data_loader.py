import xarray as xr
import time

def get_url(date):
    return f"s3://noaa-gestofs-pds/stofs_2d_glo.{date}/stofs_2d_glo.t00z.fields.cwl.nc"

def load_data(date):
    url = get_url(date)

    print(f"Opening dataset: {url}")
    start = time.time()

    ds = xr.open_dataset(
        url,
        engine="h5netcdf",
        storage_options={
            "anon": True,
            "default_block_size": 128 * 2**20
        },
        decode_times=False,
        decode_cf=False,
        drop_variables=["nvel"],
        chunks=None
    )

    print(f"Loaded in {time.time() - start:.2f}s")
    return ds