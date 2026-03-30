"""
DIAGNOSTIC TOOL
Inspect the STOFS NetCDF file structure to understand optimal access patterns
"""

import xarray as xr
import h5py
import s3fs
import time

def diagnose_file(date="20250125"):
    """
    Inspect file structure and chunking
    """
    url = f"s3://noaa-gestofs-pds/stofs_2d_glo.{date}/stofs_2d_glo.t00z.fields.cwl.nc"
    
    print("="*70)
    print(f"DIAGNOSING: {url}")
    print("="*70)
    
    # Method 1: XArray inspection
    print("\n[1] XArray Metadata Inspection")
    print("-"*70)
    
    ds = xr.open_dataset(
        url,
        engine="h5netcdf",
        storage_options={"anon": True},
        decode_times=False,
        decode_cf=False,
    )
    
    print(f"\nDataset dimensions: {dict(ds.dims)}")
    print(f"\nZeta variable shape: {ds['zeta'].shape}")
    print(f"Zeta dtype: {ds['zeta'].dtype}")
    print(f"Zeta size: {ds['zeta'].nbytes / 1e9:.2f} GB")
    
    if hasattr(ds['zeta'], 'encoding'):
        print(f"\nEncoding info:")
        for key, val in ds['zeta'].encoding.items():
            print(f"  {key}: {val}")
    
    # Method 2: Direct H5 inspection (more detailed)
    print("\n\n[2] HDF5 Direct Inspection")
    print("-"*70)
    
    try:
        # Download file header to inspect chunks
        fs = s3fs.S3FileSystem(anon=True)
        
        print("\nOpening file with h5py...")
        with fs.open(url, 'rb') as f:
            with h5py.File(f, 'r') as h5file:
                if 'zeta' in h5file:
                    zeta_h5 = h5file['zeta']
                    
                    print(f"Shape: {zeta_h5.shape}")
                    print(f"Chunks: {zeta_h5.chunks}")
                    print(f"Dtype: {zeta_h5.dtype}")
                    print(f"Compression: {zeta_h5.compression}")
                    if zeta_h5.compression:
                        print(f"Compression opts: {zeta_h5.compression_opts}")
                    
                    print(f"\nStorage info:")
                    print(f"  Chunk size: {zeta_h5.chunks}")
                    if zeta_h5.chunks:
                        chunk_bytes = 1
                        for dim_size in zeta_h5.chunks:
                            chunk_bytes *= dim_size
                        chunk_bytes *= zeta_h5.dtype.itemsize
                        print(f"  Bytes per chunk: {chunk_bytes / 1024:.1f} KB")
                        print(f"  Total chunks: {(zeta_h5.shape[0] // zeta_h5.chunks[0]) * (zeta_h5.shape[1] // zeta_h5.chunks[1])}")
    except Exception as e:
        print(f"Could not inspect with h5py: {e}")
    
    # Method 3: Test different access patterns
    print("\n\n[3] Access Pattern Benchmarks")
    print("-"*70)
    
    node_idx = 200
    
    # Test 1: Load with chunks=None
    print("\nTest 1: No chunking (chunks=None)")
    start = time.time()
    ds_nochunk = xr.open_dataset(
        url,
        engine="h5netcdf",
        storage_options={"anon": True},
        decode_times=False,
        chunks=None
    )
    data1 = ds_nochunk['zeta'].isel(node=node_idx, time=slice(0, 50)).values
    end = time.time()
    print(f"  Time: {end - start:.2f}s")
    ds_nochunk.close()
    
    # Test 2: Load with chunks='auto'
    print("\nTest 2: Auto chunking (chunks='auto')")
    start = time.time()
    ds_auto = xr.open_dataset(
        url,
        engine="h5netcdf",
        storage_options={"anon": True},
        decode_times=False,
        chunks="auto"
    )
    print(f"  Inferred chunks: {ds_auto['zeta'].chunks}")
    data2 = ds_auto['zeta'].isel(node=node_idx, time=slice(0, 50)).values
    end = time.time()
    print(f"  Time: {end - start:.2f}s")
    ds_auto.close()
    
    # Test 3: Specific chunking
    print("\nTest 3: Custom chunking (time=72, node=-1)")
    start = time.time()
    ds_custom = xr.open_dataset(
        url,
        engine="h5netcdf",
        storage_options={"anon": True},
        decode_times=False,
        chunks={'time': 72, 'node': -1}
    )
    print(f"  Applied chunks: {ds_custom['zeta'].chunks}")
    data3 = ds_custom['zeta'].isel(node=node_idx, time=slice(0, 50)).values
    end = time.time()
    print(f"  Time: {end - start:.2f}s")
    ds_custom.close()
    
    print("\n" + "="*70)
    print("DIAGNOSIS COMPLETE")
    print("="*70)
    
    ds.close()


if __name__ == "__main__":
    diagnose_file()