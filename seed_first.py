import asyncio
from uuid import uuid4
from sqlalchemy.future import select
from app.core.database import AsyncSessionLocal
from app.models.user import Role, User
from app.models.vehicle import Vehicle
from app.models.service_request import ServiceRequest, ServiceOffer
from app.models.profiles import Workshop, Mechanic, Driver
from app.models.services import Specialty, ServiceCategory
from app.models.satelites import Payment, Rating, WorkshopAlert

# Ajusta esta importación a como lo tengas en tu proyecto
from app.core.security import hash_password 

async def run_seeder():
    print("🌱 Iniciando el Súper Seeder de Asistencia Vehicular...")
    
    async with AsyncSessionLocal() as db:
        # 1. ROLES
        for r_name in ["admin", "manager", "mechanic", "driver"]:
            if not (await db.execute(select(Role).where(Role.nombre == r_name))).scalar_one_or_none():
                db.add(Role(nombre=r_name))
        await db.flush()

        # 2. ESPECIALIDADES
        especialidades_data = ["Mecánica General", "Electricidad Automotriz", "Llantería y Suspensión"]
        especialidades_db = {}
        for esp in especialidades_data:
            obj = (await db.execute(select(Specialty).where(Specialty.nombre == esp))).scalar_one_or_none()
            if not obj:
                obj = Specialty(nombre=esp, descripcion=f"Expertos en {esp}")
                db.add(obj)
            especialidades_db[esp] = obj
        await db.flush()

        # 3. CATEGORÍAS DE IA (Conectadas a Especialidad)
        categorias = [
            {"n": "Falla de Motor", "min": 500, "max": 2000, "esp": "Mecánica General"},
            {"n": "Cambio de Aceite", "min": 100, "max": 300, "esp": "Mecánica General"},
            {"n": "Cortocircuito", "min": 100, "max": 300, "esp": "Electricidad Automotriz"},
            {"n": "Batería Descargada", "min": 100, "max": 300, "esp": "Electricidad Automotriz"},
            {"n": "Llanta Pinchada", "min": 50, "max": 150, "esp": "Llantería y Suspensión"},
            {"n": "Aro Doblado", "min": 150, "max": 400, "esp": "Llantería y Suspensión"}
        ]
        
        for cat in categorias:
            cat_exist = (await db.execute(select(ServiceCategory).where(ServiceCategory.nombre == cat["n"]))).scalar_one_or_none()
            if not cat_exist:
                esp_obj = especialidades_db.get(cat["esp"])
                nueva_cat = ServiceCategory(
                    nombre=cat["n"], 
                    costo_estm_min=cat["min"], 
                    costo_estm_max=cat["max"],
                    specialty_id=esp_obj.id if esp_obj else None
                )
                db.add(nueva_cat)
        await db.flush()

        # 4. USUARIOS Y PERFILES (Manager y Taller)
        role_manager = (await db.execute(select(Role).where(Role.nombre == "manager"))).scalar_one()
        role_mech = (await db.execute(select(Role).where(Role.nombre == "mechanic"))).scalar_one()

        manager_email = "nicol@taller.com"
        manager = (await db.execute(select(User).where(User.email == manager_email))).scalar_one_or_none()
        if not manager:
            manager = User(email=manager_email, password_hash=hash_password("password123"), nombre="Nicol Manager", role_id=role_manager.id)
            db.add(manager)
            await db.flush()
            
            taller = Workshop(user_id=manager.id, nombre_taller="Taller Central Nicol", direccion="Av. Banzer")
            taller.specialties.extend([especialidades_db["Mecánica General"], especialidades_db["Electricidad Automotriz"]])
            db.add(taller)
            await db.flush()
        else:
            taller = (await db.execute(select(Workshop).where(Workshop.user_id == manager.id))).scalar_one()

        # Crear Mecánicos
        mecanicos_data = [
            {"email": "juan@taller.com", "nombre": "Juan Mecánico", "ci": "111111", "esps": ["Mecánica General", "Electricidad Automotriz"]},
            {"email": "pedro@taller.com", "nombre": "Pedro Llantero", "ci": "222222", "esps": ["Llantería y Suspensión"]}
        ]

        for m_data in mecanicos_data:
            usr = (await db.execute(select(User).where(User.email == m_data["email"]))).scalar_one_or_none()
            if not usr:
                usr = User(email=m_data["email"], password_hash=hash_password("password123"), nombre=m_data["nombre"], role_id=role_mech.id)
                db.add(usr)
                await db.flush()
                
                mech_profile = Mechanic(user_id=usr.id, ci=m_data["ci"], is_disponible=True, workshop_id=taller.id)
                for esp_nombre in m_data["esps"]:
                    mech_profile.specialties.append(especialidades_db[esp_nombre])
                db.add(mech_profile)
        await db.flush()

        # 5. POBLAR SOLICITUDES DE AUXILIO (El Historial Falso)
        print("🚗 Creando historial de auxilios falsos...")
        driver_user = (await db.execute(select(User).where(User.email == "conductor@app.com"))).scalar_one_or_none()
        if not driver_user:
            role_driver = (await db.execute(select(Role).where(Role.nombre == "driver"))).scalar_one()
            driver_user = User(email="conductor@app.com", password_hash=hash_password("123456"), nombre="Carlos Conductor", role_id=role_driver.id)
            db.add(driver_user)
            await db.flush()
            
            # -> AQUI ESTÁ LA CORRECCIÓN DEL CI Y MODELO <-
            driver_profile = Driver(user_id=driver_user.id, ci="9876543")
            db.add(driver_profile)
            await db.flush()
            
            vehiculo = Vehicle(driver_id=driver_profile.id, placa="1234-ABC", marca="Toyota", modelo="Corolla", anio=2020, color="Blanco")
            db.add(vehiculo)
            await db.flush()
        else:
            driver_profile = (await db.execute(select(Driver).where(Driver.user_id == driver_user.id))).scalar_one()
            vehiculo = (await db.execute(select(Vehicle).where(Vehicle.driver_id == driver_profile.id))).scalars().first()

        cat_motor = (await db.execute(select(ServiceCategory).where(ServiceCategory.nombre == "Falla de Motor"))).scalar_one()
        cat_llanta = (await db.execute(select(ServiceCategory).where(ServiceCategory.nombre == "Llanta Pinchada"))).scalar_one()
        juan_mech = (await db.execute(select(Mechanic).join(User).where(User.email == "juan@taller.com"))).scalar_one()

        if not (await db.execute(select(ServiceRequest))).scalars().first():
            req1 = ServiceRequest(
                driver_id=driver_profile.id, vehicle_id=vehiculo.id, category_id=cat_motor.id,
                estado="pendiente", latitud=-17.78, longitud=-63.18,
                descripcion_text="El auto se apagó de la nada y sale humo.",
                ia_tipo_danio="Mecánica General", ia_confianza=98, costo_estimado=cat_motor.costo_estm_min
            )
            req2 = ServiceRequest(
                driver_id=driver_profile.id, vehicle_id=vehiculo.id, category_id=cat_llanta.id, mechanic_id=juan_mech.id,
                estado="asignado", latitud=-17.79, longitud=-63.19,
                descripcion_text="Caí en un pozo.",
                ia_tipo_danio="Llantería y Suspensión", ia_confianza=95, costo_estimado=cat_llanta.costo_estm_min
            )
            req3 = ServiceRequest(
                driver_id=driver_profile.id, vehicle_id=vehiculo.id, category_id=cat_motor.id, mechanic_id=juan_mech.id,
                estado="completado", latitud=-17.80, longitud=-63.20,
                descripcion_text="Cambio de bujías.",
                ia_tipo_danio="Mecánica General", ia_confianza=90, costo_estimado=cat_motor.costo_estm_max, costo_final=250.0
            )
            db.add_all([req1, req2, req3])

        await db.commit() # ¡El guardado final de todo!
        print("✅ ¡Sembrado completado exitosamente! Base de datos lista.")

if __name__ == "__main__":
    asyncio.run(run_seeder())