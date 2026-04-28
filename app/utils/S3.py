import boto3
import uuid
from botocore.exceptions import NoCredentialsError

# Usa tus credenciales de AWS
s3_client = boto3.client(
    's3',
    aws_access_key_id='TU_ACCESS_KEY',
    aws_secret_access_key='TU_SECRET_KEY',
    region_name='us-east-2'
)

def upload_file_to_s3(file_obj, bucket_name, folder="si2/pedidos"):
    try:
        # Generar un nombre único para evitar sobrescribir fotos
        file_extension = file_obj.filename.split(".")[-1]
        object_name = f"{folder}/{uuid.uuid4()}.{file_extension}"
        
        # Subir el archivo
        s3_client.upload_fileobj(file_obj.file, bucket_name, object_name)
        
        # Retornar la URL pública
        return f"https://{bucket_name}.s3.us-east-2.amazonaws.com/{object_name}"
    except Exception as e:
        print(f"Error al subir a S3: {e}")
        return None