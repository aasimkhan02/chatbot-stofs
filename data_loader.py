import xarray as xr
import s3fs

BASE = "noaa-gestofs-pds"

def get_points_url(date):
    return f"s3://{BASE}/stofs_2d_glo.{date}/stofs_2d_glo.t00z.points.cwl.nc"

def get_fields_url(date):
    return f"s3://{BASE}/stofs_2d_glo.{date}/stofs_2d_glo.t00z.fields.cwl.nc"

def load_points(date):
    """
    Points file is NetCDF3 (classic CDF format) — must use scipy engine, not h5netcdf.
    ~5 MB file, loads in seconds.
    """
    fs = s3fs.S3FileSystem(anon=True)
    ds = xr.open_dataset(
        fs.open(get_points_url(date), "rb"),
        engine="scipy",          # NetCDF3 classic — h5netcdf will reject it
        decode_times=False,
        decode_cf=False,
    )
    return ds

def load_fields(date):
    """
    Fields file is NetCDF4/HDF5 — h5netcdf is correct here.
    ~2-4 GB, single-node queries are slow by design (see README).
    """
    fs = s3fs.S3FileSystem(anon=True)
    ds = xr.open_dataset(
        fs.open(get_fields_url(date), "rb"),
        engine="h5netcdf",
        decode_times=False,
        decode_cf=False,
        drop_variables=["nvel"],
        chunks={"time": 50},
    )
    return ds

def load_data(date, use_points=True):
    if use_points:
        return load_points(date)
    return load_fields(date)