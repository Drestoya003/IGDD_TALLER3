import boto3

s3 = boto3.client('s3')

bucket_name = 'taller3-amd-smm-ueia-igdd'

def bucket_exists(bucket_name):
    try:
        s3.head_bucket(Bucket=bucket_name)
        return True
    except:
        return False

if bucket_exists(bucket_name):
    print(f'Bucket "{bucket_name}" already exists.')
else:
    s3.create_bucket(Bucket=bucket_name)
    print(f'Bucket "{bucket_name}" created successfully.')


#-------------------------------------------
#Creo "zonas" dentro del bucket como raw/cleaned/curated
#-------------------------------------------

folders = ['raw/', 'cleaned/', 'curated/']

for folder in folders:
    s3.put_object(Bucket=bucket_name, Key=folder)
    print(f'Folder "{folder}" created in bucket "{bucket_name}".')

