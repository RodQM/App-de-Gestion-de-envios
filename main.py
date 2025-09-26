from typing import List, Optional
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from fastapi.responses import HTMLResponse, RedirectResponse

# ================== METADATOS / DESCRIPCIÓN ==================
app = FastAPI(
    title="Gestión de Envíos Práctica 2",
    version="1.0.0",
    description=(
        "API de práctica para **crear, consultar, actualizar y borrar** paquetes/envíos.\n\n"
        "Realizada por Rodrigo Quiñones Mayorga\n\n"
        "Los datos viven en memoria (se pierden al reiniciar el servidor)."
    ),
    contact={
        "name": "Algún problema, mandar mensaje a este correo",
        "email": "rqm@hotmail.es"
    },
)

# ================== MODELOS ==================
class PaqueteBase(BaseModel):
    ganancia: float = Field(..., ge=0, description="Ganancia esperada (≥ 0)")
    peso: float = Field(..., gt=0, description="Peso del paquete en kg (> 0)")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"ganancia": 1200.5, "peso": 3.75},
                {"ganancia": 250.0, "peso": 0.5},
            ]
        }
    }


class Paquete(PaqueteBase):
    id: int = Field(..., description="Identificador interno del envío")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"id": 1, "ganancia": 1200.5, "peso": 3.75},
            ]
        }
    }


class PaqueteUpdate(BaseModel):
    ganancia: Optional[float] = Field(None, ge=0, description="Ganancia esperada (≥ 0)")
    peso: Optional[float] = Field(None, gt=0, description="Peso del paquete en kg (> 0)")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"ganancia": 1500},   # sólo ganancia
                {"peso": 4.8},        # sólo peso
                {"ganancia": 900, "peso": 2.1},  # ambos
            ]
        }
    }

# ================== 'BD' EN MEMORIA ==================
envios: List[Paquete] = []
current_id: int = 1

# ================== HELPERS ==================
def get_paquete(paquete_id: int) -> Paquete:
    p = next((x for x in envios if x.id == paquete_id), None)
    if p is None:
        raise HTTPException(status_code=404, detail="Paquete no encontrado")
    return p

# ================== ENDPOINTS ==================
@app.get("/health", tags=["utilidad"], summary="Ping del servicio")
def health():
    return {"status": "ok"}


@app.post(
    "/reset",
    tags=["utilidad"],
    status_code=status.HTTP_204_NO_CONTENT,
    summary="(Demo) Borra todos los envíos y reinicia el contador",
)
def reset():
    global envios, current_id
    envios = []
    current_id = 1
    return None


# -------- CRUD principal --------
@app.get(
    "/envios",
    response_model=List[Paquete],
    tags=["envíos"],
    summary="Listar envíos",
    description="Devuelve **todos** los paquetes almacenados (ordenados por id ascendente).",
)
def listar_envios():
    return sorted(envios, key=lambda x: x.id)


@app.get(
    "/envios/{paquete_id}",
    response_model=Paquete,
    tags=["envíos"],
    summary="Obtener un envío por ID",
)
def obtener_envio(paquete_id: int):
    return get_paquete(paquete_id)


@app.post(
    "/envios",
    response_model=Paquete,
    status_code=status.HTTP_201_CREATED,
    tags=["envíos"],
    summary="Crear envío",
    responses={201: {"description": "Creado"}},
)
def crear_envio(payload: PaqueteBase):
    global current_id
    paquete = Paquete(id=current_id, **payload.model_dump())
    envios.append(paquete)
    current_id += 1
    return paquete


@app.put(
    "/envios/{paquete_id}",
    response_model=Paquete,
    tags=["envíos"],
    summary="Reemplazar envío (PUT)",
    description="Reemplaza **todo** el recurso. Si no existe, responde 404.",
)
def reemplazar_envio(paquete_id: int, payload: PaqueteBase):
    p = get_paquete(paquete_id)
    p.ganancia = payload.ganancia
    p.peso = payload.peso
    return p


@app.patch(
    "/envios/{paquete_id}",
    response_model=Paquete,
    tags=["envíos"],
    summary="Actualizar parcialmente (PATCH)",
    description="Actualiza **solo** los campos presentes en el cuerpo.",
)
def actualizar_envio(paquete_id: int, payload: PaqueteUpdate):
    p = get_paquete(paquete_id)
    data = payload.model_dump(exclude_unset=True)
    if "ganancia" in data:
        p.ganancia = data["ganancia"]
    if "peso" in data:
        p.peso = data["peso"]
    return p


@app.delete(
    "/envios/{paquete_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["envíos"],
    summary="Borrar envío",
)
def borrar_envio(paquete_id: int):
    _ = get_paquete(paquete_id)  # valida existencia
    global envios
    envios = [x for x in envios if x.id != paquete_id]
    return None

