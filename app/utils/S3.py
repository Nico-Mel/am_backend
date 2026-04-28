import boto3
import uuid

# Usa tus variables de entorno (settings) de nuevo, ya sabemos que la llave funciona
from app.core.config import get_settings
settings = get_settings()

s3_client = boto3.client(
    's3',
    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    region_name='us-east-2'
)

def upload_file_to_s3(file_obj, bucket_name, folder="si2/pedidos"):
    try:
        file_obj.file.seek(0)
        file_extension = file_obj.filename.split(".")[-1]
        object_name = f"{folder}/{uuid.uuid4()}.{file_extension}"
        
        # Le quitamos el ACL problemático
        s3_client.upload_fileobj(
            file_obj.file, 
            bucket_name, 
            object_name,
            ExtraArgs={
                'ContentType': f'image/{file_extension}'
            }
        )
        return f"https://{bucket_name}.s3.us-east-2.amazonaws.com/{object_name}"
        
    except Exception as e:
        print(f"🚨 AWS GRITA ERROR EXACTO: {str(e)}")
        return None