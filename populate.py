import boto3
import pandas as pd
import os
from io import BytesIO
#----------------------------------
# Variables generales
#----------------------------------

#var s3
s3 = boto3.client('s3')
#fuente de datos
data='/home/destro/IDD/tecerTaller/july/yellow_tripdata_2025-07.parquet'
rawFile=os.path.basename(data)
# Separar el nombre y la extensión
file_name, file_ext = os.path.splitext(rawFile)
#definimos df
df=pd.read_parquet(data)
#nombre del bucket en s3
bucket_name='taller3-amd-smm-ueia-igdd'

#el archivo existe en el bucket?
def file_exists(bucket_name, file_name):
    try:
        s3.head_object(Bucket=bucket_name, Key=file_name)
        return True
    except:
        return False


#-----------------------------
# Se guardan los datos de cada mes en la 'zona' raw
#-----------------------------
bucket_name='taller3-amd-smm-ueia-igdd'
folderRaw=f'raw/{rawFile}'

#upload file to /raw
if file_exists(bucket_name, folderRaw):
    print(f"File '{rawFile}' already exists in bucket '{bucket_name}'")
else:
    s3.upload_file(data, bucket_name, folderRaw)
    print(f"File '{rawFile}' uploaded to raw folder successfully")




#-------------------------------------------------------------------------------------
# Se guardan los datos de cada mes en la 'zona' cleaned, datos limpios y normalizados
# Por ahora cumpliran 3 filtros: fechas y textos normalizados?/datos nulos?/datos correctos?
#-------------------------------------------------------------------------------------
#fechas y textos normalizados?

#check para variables nulas
if df.isnull().values.any():
    print("There are null values in the DataFrame.")
    # se llenan las columnas
    fill_values = {}
    for col in df.columns:
        if df[col].dtype == 'object':
            fill_values[col] = ''
        else:
            fill_values[col] = 0
    df.fillna(fill_values, inplace=True)
    print("Null values filled appropriately.")
else:
    print("No null values found in the DataFrame.")


#formato que deben cumplir
format="%Y-%m-%d %H:%M:%S"

#Verifico si las fechas cumplen el formato
df['tpep_pickup_datetime']=pd.to_datetime(df['tpep_pickup_datetime'], format=format, errors='coerce')
df['tpep_dropoff_datetime']=pd.to_datetime(df['tpep_dropoff_datetime'], format=format, errors='coerce')

#arreglo formato
if df['tpep_pickup_datetime'].isna().any() or df['tpep_dropoff_datetime'].isna().any():
    print("There are pickup dates that don't match the format.")
    df['tpep_pickup_datetime'].fillna(pd.Timestamp("2024-01-01 00:00:00"), inplace=True)
    df['tpep_dropoff_datetime'].fillna(pd.Timestamp("2024-01-01 00:00:00"), inplace=True)
else:
    print("All dates match the required format.")

#hay datos numericos negativos?
cols_to_check = ['VendorID', 'passenger_count', 'trip_distance', 'RatecodeID', 'PULocationID', 'DOLocationID', 'payment_type', 'fare_amount',
 'extra', 'mta_tax', 'tip_amount', 'tolls_amount', 'improvement_surcharge', 'total_amount', 'congestion_surcharge', 'Airport_fee', 'cbd_congestion_fee']
negative_data = (df[cols_to_check] < 0).any().any()

if negative_data:
    print("There are negative values in some columns")
    df[cols_to_check] = df[cols_to_check].abs()
else:
    print("No negative values found in the specified columns.")

cleanedFolder = f"cleaned/{file_name}-cleaned{file_ext}"
if file_exists(bucket_name, cleanedFolder):
    print(f"File '{cleanedFolder}' already exists in bucket '{bucket_name}'")
else:
    buffer = BytesIO()
    df.to_parquet(buffer)
    buffer.seek(0)
    s3.upload_fileobj(buffer, bucket_name, cleanedFolder)
    print(f"File '{cleanedFolder}' uploaded to cleaned folder successfully")

#----------------------------------------------------------------
#se guardan los datos en la 'zona' curated, con 3 archivos que representan consultas o analisis 
#----------------------------------------------------------------

#resumen diario de los viajes en taxi por la distancia recorrida, el monto total y conteo de pasajeros
df['pickup_date'] = df['tpep_pickup_datetime'].dt.date

daily_summary = df.groupby('pickup_date').agg({
    'trip_distance': 'mean',
    'total_amount': 'sum',
    'passenger_count': 'sum'
}).reset_index()

#Método de pago más usado
# Contar los valores existentes
payment_counts = df['payment_type'].value_counts().sort_index()

# Asegurar que todos los valores de 0 a 6 estén presentes
payment_counts = payment_counts.reindex(range(7), fill_value=0)


#a que horas se suele cobrar más el recargo por congestión
df['hour'] = df['tpep_pickup_datetime'].dt.hour
surcharge_count = df[df['congestion_surcharge'] > 0].groupby('hour').size().reset_index(name='count')
#------------------------------------------------------
#Se suben los archivos como .parquet al bucket de S3
#------------------------------------------------------
#resumen diario de los viajes en taxi por la distancia recorrida, el monto total y conteo de pasajeros
buffer = BytesIO()
daily_summary.to_parquet(buffer)
buffer.seek(0)
s3.upload_fileobj(buffer, bucket_name, "curated/daily_summary_curated.parquet")
print("Daily summary uploaded to curated folder")

# contabilidad de los métodos de pago
buffer = BytesIO()
payment_counts.to_frame('count').to_parquet(buffer)
buffer.seek(0)
s3.upload_fileobj(buffer, bucket_name, "curated/payment_counts_curated.parquet")
print("Payment counts uploaded to curated folder")

# a que horas se suele pagar más por el recargo de congestión
buffer = BytesIO()
surcharge_count.to_parquet(buffer)
buffer.seek(0)
s3.upload_fileobj(buffer, bucket_name, "curated/surcharge_count_curated.parquet")
print("Surcharge count uploaded to curated folder")

















