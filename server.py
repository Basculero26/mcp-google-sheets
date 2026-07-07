"""
Servidor MCP: capa fina de protocolo sobre SheetRepository.

Cada tool es un envoltorio delgado: valida/recibe parametros del modelo,
llama al core, y devuelve un resultado que el modelo pueda interpretar.
Esta capa NO contiene logica de negocio - eso vive en core/sheet_repository.py
"""

import os
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from core.sheet_repository import SheetRepository

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

mcp = FastMCP("ideas-sheet")

repo = SheetRepository(
    credentials_path=os.getenv("CREDENTIALS_PATH"),
    sheet_id=os.getenv("SHEET_ID"),
    worksheet_name="IDEAS",
)


@mcp.tool()
def listar_ideas(categoria: str = "", estado: str = "") -> list[dict]:
    """
    Lista las ideas guardadas en la hoja. Si se indica categoria y/o estado,
    filtra solo las ideas que coincidan exactamente con esos valores.
    Usar sin parametros para traer todas las ideas.
    """
    filters = {}
    if categoria:
        filters["Categoría"] = categoria
    if estado:
        filters["Estado"] = estado
    return repo.list_records(filters or None)


@mcp.tool()
def buscar_ideas(consulta: str) -> list[dict]:
    """
    Busca ideas cuyo contenido (en cualquier columna) contenga el texto
    de la consulta. Es una busqueda de texto libre, no exacta - util
    para pedidos como "busca ideas relacionadas con drones".
    """
    return repo.search(consulta)


@mcp.tool()
def agregar_idea(idea_original: str, categoria: str = "", resumen: str = "") -> dict:
    """
    Agrega una nueva idea a la hoja. El id se genera automaticamente,
    el Estado se establece en "Nueva" y la Fecha se deja vacia (la puede
    completar el flujo de Make si corresponde). Solo idea_original es
    obligatorio; categoria y resumen son opcionales.
    """
    data = {
        "idea original": idea_original,
        "Categoría": categoria,
        "Resumen": resumen,
        "Estado": "Nueva",
    }
    return repo.create_record(data)


@mcp.tool()
def actualizar_estado_idea(id_idea: str, nuevo_estado: str) -> dict:
    """
    Cambia el Estado de una idea existente, identificada por su id.
    Ejemplos de nuevo_estado: "Nueva", "En análisis", "Descartada", "En desarrollo".
    Antes de llamar esta tool, confirma con el usuario cual idea exacta
    quiere modificar si hay ambiguedad (por ejemplo, si el usuario la
    describe por nombre en vez de dar el id, usa buscar_ideas primero).
    Devuelve el registro actualizado, o un mensaje de error si el id no existe.
    """
    resultado = repo.update_record(id_idea, {"Estado": nuevo_estado})
    if resultado is None:
        return {"error": f"No se encontro ninguna idea con id '{id_idea}'."}
    return resultado


@mcp.tool()
def eliminar_idea(id_idea: str) -> dict:
    """
    Elimina permanentemente la fila de una idea, identificada por su id.
    Esta accion es IRREVERSIBLE. Antes de llamar esta tool, siempre
    confirma explicitamente con el usuario mostrandole que idea se va
    a borrar (usa buscar_ideas o listar_ideas para mostrarsela primero).
    """
    eliminado = repo.delete_record(id_idea)
    if not eliminado:
        return {"error": f"No se encontro ninguna idea con id '{id_idea}'."}
    return {"eliminado": True, "id": id_idea}


if __name__ == "__main__":
    mcp.run()