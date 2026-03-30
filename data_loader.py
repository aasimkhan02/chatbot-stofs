import xarray as xr
import s3fs

def get_url(date):
    return f"s3://noaa-gestofs-pds/stofs_2d_glo.{date}/stofs_2d_glo.t00z.fields.cwl.nc"

def load_data(date):
    fs = s3fs.S3FileSystem(anon=True)

    ds = xr.open_dataset(
        fs.open(get_url(date)),
        engine="h5netcdf",
        decode_times=False,
        decode_cf=False,
        drop_variables=["nvel"],
        chunks={"time": 50}
    )

    return ds