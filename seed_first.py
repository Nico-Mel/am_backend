import asyncio
import random
from datetime import datetime, timedelta
from sqlalchemy.future import select
from app.core.database import AsyncSessionLocal
from app.models.user import Role, User
from app.models.vehicle import Vehicle
from app.models.service_request import ServiceRequest
from app.models.profiles import Workshop, Mechanic, Driver
from app.models.services import Specialty, ServiceCategory
from app.models.satelites import Rating
from app.core.security import hash_password 

async def run_seeder():
    print("🚀 Iniciando Seeder Masivo (+100 registros) para la UAGRM...")
    
    async with AsyncSessionLocal() as db:
        # 1. ROLES
        for r_name in ["admin", "manager", "mechanic", "driver"]:
            if not (await db.execute(select(Role).where(Role.nombre == r_name))).scalar_one_or_none():
                db.add(Role(nombre=r_name))
        await db.flush()

        role_manager = (await db.execute(select(Role).where(Role.nombre == "manager"))).scalar_one()
        role_mech = (await db.execute(select(Role).where(Role.nombre == "mechanic"))).scalar_one()
        role_driver = (await db.execute(select(Role).where(Role.nombre == "driver"))).scalar_one()

        # 2. ESPECIALIDADES (Aumentadas)
        especialidades_data = [
            "Mecánica General", "Electricidad Automotriz", "Llantería y Suspensión", 
            "Frenos y Dirección", "Sistemas Híbridos", "Chapa y Pintura"
        ]
        especialidades_db = {}
        for esp in especialidades_data:
            obj = (await db.execute(select(Specialty).where(Specialty.nombre == esp))).scalar_one_or_none()
            if not obj:
                obj = Specialty(nombre=esp, descripcion=f"Expertos en {esp} de alta gama")
                db.add(obj)
            especialidades_db[esp] = obj
        await db.flush()

        # 3. CATEGORÍAS (Para el prompt de Gemini)
        categorias = [
            {"n": "Falla de Motor", "min": 500, "max": 2000, "esp": "Mecánica General"},
            {"n": "Cambio de Aceite", "min": 100, "max": 300, "esp": "Mecánica General"},
            {"n": "Cortocircuito", "min": 100, "max": 300, "esp": "Electricidad Automotriz"},
            {"n": "Batería Descargada", "min": 100, "max": 300, "esp": "Electricidad Automotriz"},
            {"n": "Llanta Pinchada", "min": 50, "max": 150, "esp": "Llantería y Suspensión"},
            {"n": "Aro Doblado", "min": 150, "max": 400, "esp": "Llantería y Suspensión"},
            {"n": "Cambio de Pastillas", "min": 200, "max": 500, "esp": "Frenos y Dirección"},
            {"n": "Falla de Inversor", "min": 800, "max": 3000, "esp": "Sistemas Híbridos"},
            {"n": "Abolladura Leve", "min": 300, "max": 800, "esp": "Chapa y Pintura"}
        ]
        
        categorias_db = {}
        for cat in categorias:
            cat_obj = (await db.execute(select(ServiceCategory).where(ServiceCategory.nombre == cat["n"]))).scalar_one_or_none()
            if not cat_obj:
                esp_obj = especialidades_db.get(cat["esp"])
                cat_obj = ServiceCategory(nombre=cat["n"], costo_estm_min=cat["min"], costo_estm_max=cat["max"], specialty_id=esp_obj.id if esp_obj else None)
                db.add(cat_obj)
            categorias_db[cat["n"]] = cat_obj
        await db.flush()

        # 4. TALLERES TEMÁTICOS Y MECÁNICOS
        talleres_info = [
            {"email": "nicol@fastandfurious.com", "nombre": "Nicol Manager", "taller": "Toretto's Garage", "dom": "fastandfurious.com"},
            {"email": "vane@tokyodrift.com", "nombre": "Vane Manager", "taller": "Han's Tuning", "dom": "tokyodrift.com"},
            {"email": "jae@hedylamarr.com", "nombre": "Jae Manager", "taller": "Lamarr Tech Automotriz", "dom": "hedylamarr.com"}
        ]

        mecanicos_por_taller = {}
        for index, t_data in enumerate(talleres_info):
            # Manager
            manager = (await db.execute(select(User).where(User.email == t_data["email"]))).scalar_one_or_none()
            if not manager:
                manager = User(email=t_data["email"], password_hash=hash_password("password123"), nombre=t_data["nombre"], role_id=role_manager.id)
                db.add(manager)
                await db.flush()
                taller = Workshop(user_id=manager.id, nombre_taller=t_data["taller"], direccion=f"Barrio Lindo, Calle {index+1}")
                taller.specialties.extend(list(especialidades_db.values()))
                db.add(taller)
                await db.flush()
            else:
                taller = (await db.execute(select(Workshop).where(Workshop.user_id == manager.id))).scalar_one()

            # 7 Mecánicos por taller para que sea robusto
            mecanicos_por_taller[taller.id] = []
            for i in range(1, 8):
                m_email = f"mecanico{i}@{t_data['dom']}"
                usr_mech = (await db.execute(select(User).where(User.email == m_email))).scalar_one_or_none()
                if not usr_mech:
                    usr_mech = User(email=m_email, password_hash=hash_password("password123"), nombre=f"Mecánico {i} - {taller.nombre_taller}", role_id=role_mech.id)
                    db.add(usr_mech)
                    await db.flush()
                    
                    # avg_rating ya nace con valor para que el front lo pinte
                    mech_profile = Mechanic(
                        user_id=usr_mech.id, ci=f"200{index}{i}", 
                        is_disponible=True, workshop_id=taller.id,
                        avg_rating=round(random.uniform(4.0, 5.0), 1) 
                    )
                    mech_profile.specialties.extend(random.sample(list(especialidades_db.values()), 3))
                    db.add(mech_profile)
                    await db.flush()
                    mecanicos_por_taller[taller.id].append(mech_profile)

        # 5. 20 CONDUCTORES
        print("🚘 Generando 20 Conductores...")
        conductores = []
        for i in range(1, 21):
            c_email = f"cliente{i}@gmail.com"
            drv = (await db.execute(select(User).where(User.email == c_email))).scalar_one_or_none()
            if not drv:
                drv = User(email=c_email, password_hash=hash_password("123456"), nombre=f"Conductor UAGRM {i}", role_id=role_driver.id)
                db.add(drv)
                await db.flush()
                drv_prof = Driver(user_id=drv.id, ci=f"7000{i}")
                db.add(drv_prof)
                await db.flush()
                vehiculo = Vehicle(driver_id=drv_prof.id, placa=f"BOL-{i}23", marca="Suzuki", modelo="Swift", anio=2023, color="Azul")
                db.add(vehiculo)
                await db.flush()
            else:
                drv_prof = (await db.execute(select(Driver).where(Driver.user_id == drv.id))).scalar_one()
                vehiculo = (await db.execute(select(Vehicle).where(Vehicle.driver_id == drv_prof.id))).scalars().first()
            conductores.append({"perfil": drv_prof, "vehiculo": vehiculo})

        # 6. HISTORIAL MASIVO (+100 Registros)
        print("🚨 Generando historial de servicios...")
        talleres_db = (await db.execute(select(Workshop))).scalars().all()
        
        for taller in talleres_db:
            mecanicos_taller = mecanicos_por_taller[taller.id]
            # 35 servicios completados por cada taller
            for i in range(35):
                drv_data = random.choice(conductores)
                mech_data = random.choice(mecanicos_taller)
                cat_obj = random.choice(list(categorias_db.values()))
                
                dias_atras = random.randint(1, 90)
                fecha_creacion = datetime.now() - timedelta(days=dias_atras)
                costo_f = round(random.uniform(cat_obj.costo_estm_min, cat_obj.costo_estm_max), 2)

                req = ServiceRequest(
                    driver_id=drv_data["perfil"].id, vehicle_id=drv_data["vehiculo"].id, 
                    category_id=cat_obj.id, mechanic_id=mech_data.id,
                    estado="completado", latitud=-17.78, longitud=-63.18,
                    descripcion_text=f"Servicio histórico de {cat_obj.nombre}",
                    ia_tipo_danio=cat_obj.nombre, ia_confianza=90, costo_final=costo_f,
                    created_at=fecha_creacion, comp_date=fecha_creacion + timedelta(hours=2)
                )
                db.add(req)
                await db.flush()

                # Ratings (Asegurando el nombre de las columnas que vimos en el error)
                estrellas = random.choices([4, 5], weights=[30, 70])[0]
                rating = Rating(
                    request_id=req.id, driver_id=drv_data["perfil"].id, 
                    mechanic_id=mech_data.id, puntuacion=estrellas, 
                    comment="Excelente atención en este taller."
                )
                db.add(rating)
        # 7. GENERAR 5 SOLICITUDES PENDIENTES (Para la demo en vivo)
        print("🚨 Generando 5 solicitudes pendientes para la demostración...")
        
        # Usamos conductores y categorías al azar para que varíe
        for i in range(5):
            drv_data = conductores[i] # Tomamos los primeros 5 conductores
            cat_obj = random.choice(list(categorias_db.values()))
            
            # Coordenadas aleatorias cerca del centro de Santa Cruz
            lat_random = -17.783 + random.uniform(-0.02, 0.02)
            lon_random = -63.182 + random.uniform(-0.02, 0.02)

            req_pendiente = ServiceRequest(
                driver_id=drv_data["perfil"].id, 
                vehicle_id=drv_data["vehiculo"].id, 
                category_id=cat_obj.id, 
                mechanic_id=None, # IMPORTANTE: En pendiente no hay mecánico todavía
                estado="pendiente", 
                latitud=lat_random, 
                longitud=lon_random,
                descripcion_text=f"Auxilio solicitado hoy: {cat_obj.nombre}. Necesito ayuda pronto.",
                ia_tipo_danio=cat_obj.nombre, 
                ia_confianza=random.randint(92, 99), 
                costo_estimado=cat_obj.costo_estm_min,
                created_at=datetime.now() # Fecha de hoy
            )
            db.add(req_pendiente)

        await db.commit()
        print("✅ ¡SEMBRADO MASIVO COMPLETADO! La base de datos está lista para cualquier reporte de BI.")

if __name__ == "__main__":
    asyncio.run(run_seeder())