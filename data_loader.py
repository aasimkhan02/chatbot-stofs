import xarray as xr

def get_url(date):
    return f"s3://noaa-gestofs-pds/stofs_2d_glo.{date}/stofs_2d_glo.t00z.fields.cwl.nc"

def load_data(date):
    url = get_url(date)

    ds = xr.open_dataset(
        url,
        engine="h5netcdf",
        storage_options={"anon": True},
        decode_times=False,
        decode_cf=False,
        drop_variables=["nvel"],
        chunks={"time": 10}
    )

    return ds