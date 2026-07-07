\# MCP Server para Google Sheets



Un servidor \[MCP (Model Context Protocol)](https://modelcontextprotocol.io) construido desde cero en Python que le da a Claude acceso, en lenguaje natural, a una hoja de Google Sheets real — leer, buscar, crear, actualizar y eliminar registros.



No es un conector genérico copiado de un tutorial: es una base de arquitectura pensada para reutilizarse en cualquier dominio (gestión de ideas, inventario, CRM, tareas) cambiando solo la capa de configuración, no el motor.



\## Por qué existe este proyecto



Construí esto para entender MCP en profundidad — no solo para tener "un demo que funciona", sino para tomar decisiones de arquitectura defendibles: qué va en la capa de protocolo, qué va en la lógica de negocio, cómo se diseña una tool para que un modelo la use bien, y qué salvaguardas necesita una acción irreversible como un `delete`.



El caso de uso real detrás de este servidor: uso un flujo de Telegram → Make → Google Sheets para capturar ideas de negocio a medida que se me ocurren. Este servidor MCP convierte esa hoja estática en algo consultable y accionable en lenguaje natural — "¿cuál es la idea con mayor score en Fintech?", "marcá esta idea como descartada" — sin abrir el Sheet. Es la misma arquitectura que necesitaría cualquier negocio que quiera que un agente de IA opere sobre sus datos operativos reales.



\## Arquitectura



El proyecto está deliberadamente separado en capas independientes:



```

Claude (host MCP)          -> interpreta lenguaje natural

&#x20;       |

Servidor MCP (server.py)   -> expone tools, valida inputs, no tiene lógica de negocio

&#x20;       |

Core (core/sheet\_repository.py) -> lógica real (CRUD), no sabe que existe MCP

&#x20;       |

Google Sheets API          -> almacenamiento

```



\*\*Por qué esta separación importa:\*\* la capa `core` se puede probar, importar y reutilizar sin ningún concepto de MCP — se valida con un script simple o con tests unitarios. Si mañana este mismo core se conecta a una API REST en vez de a Claude, no cambia una línea. Migrar este proyecto a otro dominio (inventario, CRM) implica tocar la capa de configuración y las tools, no reescribir el motor.



\## Decisiones de diseño (y por qué)



| Decisión | Alternativa considerada | Por qué esta opción |

|---|---|---|

| Identificador de fila: UUID generado por código | Índice de fila de la hoja | Los índices se rompen si alguien reordena o borra filas manualmente. Un id inmutable es la base de cualquier arquitectura CRUD confiable. |

| Autenticación con Service Account | OAuth de usuario | No requiere aprobación humana en cada arranque — necesario para un proceso que corre en background. |

| `gspread` sobre la API REST cruda de Google | `google-api-python-client` | Menor fricción para iterar rápido sin sacrificar control real sobre lecturas/escrituras. |

| Confirmación explícita en `update`/`delete` | Ejecutar directo | Las tools destructivas incluyen instrucciones en su propia descripción para que el modelo confirme con el usuario antes de actuar — la seguridad vive en el diseño de la interfaz, no solo en el código. |



\*\*Un bug real que encontré y corregí:\*\* la primera versión de la función que autogenera ids fallaba silenciosamente cuando toda la columna estaba vacía, porque la API de Sheets no devuelve celdas vacías al final de una columna sin datos después. La detección de filas vacías se rediseñó para basarse en `get\_all\_records()` en vez de `col\_values()`, aprovechando que otras columnas de la fila sí tienen datos. Quedó documentado en el código como nota de diseño, no solo corregido.



\## Qué puede hacer hoy



\- `listar\_ideas` — lista o filtra registros por categoría/estado

\- `buscar\_ideas` — búsqueda de texto libre en todos los campos

\- `agregar\_idea` — crea un registro nuevo con id autogenerado

\- `actualizar\_estado\_idea` — modifica el estado de un registro existente

\- `eliminar\_idea` — borra un registro, con confirmación obligatoria antes de ejecutar



\## Stack



Python · \[SDK oficial de MCP](https://github.com/modelcontextprotocol/python-sdk) (`FastMCP`) · `gspread` · Google Service Account · `python-dotenv`



\## Cómo correrlo



```bash

git clone https://github.com/Basculero26/mcp-google-sheets.git

cd mcp-google-sheets

python -m venv venv

venv\\Scripts\\activate       # Windows

pip install gspread google-auth mcp python-dotenv



\# Crear .env con:

\# CREDENTIALS\_PATH=ruta/a/tu/credentials.json

\# SHEET\_ID=el\_id\_de\_tu\_google\_sheet



python server.py

```



Después, agregalo como servidor MCP local en Claude Desktop (Configuración → Desarrollador → Editar configuración) apuntando al `python.exe` de tu entorno virtual y a `server.py`.



\## Hacia dónde va esto



La misma base (`core` + capa MCP + configuración externa) es el punto de partida para conectar un agente de IA a cualquier operación que hoy vive en una hoja de cálculo — seguimiento de inventario, pipeline de ventas, gestión de tareas. La parte difícil (arquitectura, autenticación, manejo seguro de escrituras) ya está resuelta acá; adaptarla a un dominio nuevo es, sobre todo, trabajo de configuración.

