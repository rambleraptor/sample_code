from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uvicorn
import base64
import uuid

app = FastAPI()

@app.middleware("http")
async def log_requests(request: Request, call_next):
    print(f"DEBUG: REST Catalog received {request.method} {request.url}")
    response = await call_next(request)
    return response

# --- Iceberg Models ---

class ConfigResponse(BaseModel):
    defaults: Dict[str, str] = {}
    overrides: Dict[str, str] = {}
    capabilities: List[str] = ["arrow-flight"]

class TableIdentifier(BaseModel):
    namespace: List[str]
    name: str

class Schema(BaseModel):
    type: str = "struct"
    fields: List[Dict[str, Any]]

class PartitionSpec(BaseModel):
    spec_id: int = 0
    fields: List[Dict[str, Any]] = []

class TableMetadata(BaseModel):
    format_version: int = Field(2, alias="format-version")
    table_uuid: str = Field(str(uuid.uuid4()), alias="table-uuid")
    location: str = "s3://dummy/table"
    last_sequence_number: int = Field(0, alias="last-sequence-number")
    last_updated_ms: int = Field(1600000000000, alias="last-updated-ms")
    last_column_id: int = Field(3, alias="last-column-id")
    schemas: List[Dict[str, Any]]
    current_schema_id: int = Field(0, alias="current-schema-id")
    partition_specs: List[Dict[str, Any]] = Field([{"spec-id": 0, "fields": []}], alias="partition-specs")
    default_spec_id: int = Field(0, alias="default-spec-id")
    last_partition_id: int = Field(999, alias="last-partition-id")
    properties: Dict[str, str] = {}
    snapshots: List[Dict[str, Any]] = []
    current_snapshot_id: int = Field(-1, alias="current-snapshot-id")
    snapshot_log: List[Dict[str, Any]] = Field([], alias="snapshot-log")
    metadata_log: List[Dict[str, Any]] = Field([], alias="metadata-log")
    sort_orders: List[Dict[str, Any]] = Field([{"order-id": 0, "fields": []}], alias="sort-orders")
    default_sort_order_id: int = Field(0, alias="default-sort-order-id")

class LoadTableResponse(BaseModel):
    metadata_location: str = Field("s3://dummy/table/metadata/v1.metadata.json", alias="metadata-location")
    metadata: Dict[str, Any]

class FlightEndpoint(BaseModel):
    ticket: str # Base64 encoded
    locations: List[str]

class FlightScanTask(BaseModel):
    endpoint: FlightEndpoint
    task_id: str = Field(str(uuid.uuid4()), alias="task-id")

class PlanTableScanResponse(BaseModel):
    status: str = "completed"
    plan_id: str = Field(str(uuid.uuid4()), alias="plan-id")
    flight_scan_tasks: List[FlightScanTask] = Field([], alias="flight-scan-tasks")

# --- Endpoints ---

@app.get("/v1/config")
async def get_config():
    return ConfigResponse()

@app.get("/v1/namespaces/{namespace}/tables/{table}")
async def load_table(namespace: str, table: str):
    # Dummy schema matching generate_data.py
    schema_obj = {
        "type": "struct",
        "schema-id": 0,
        "fields": [
            {"id": 1, "name": "id", "required": True, "type": "long"},
            {"id": 2, "name": "name", "required": False, "type": "string"},
            {"id": 3, "name": "value", "required": False, "type": "long"}
        ]
    }

    metadata = {
        "format-version": 2,
        "table-uuid": str(uuid.uuid4()),
        "location": f"flight://{namespace}/{table}",
        "last-sequence-number": 1,
        "last-updated-ms": 1600000000000,
        "last-column-id": 3,
        "schemas": [schema_obj],
        "current-schema-id": 0,
        "partition-specs": [{"spec-id": 0, "fields": []}],
        "default-spec-id": 0,
        "last-partition-id": 999,
        "properties": {},
        "snapshots": [],
        "current-snapshot-id": -1,
        "sort-orders": [{"order-id": 0, "fields": []}],
        "default-sort-order-id": 0
    }
    
    return {
        "metadata-location": "flight://metadata",
        "metadata": metadata
    }

@app.post("/v1/namespaces/{namespace}/tables/{table}/plan")
async def plan_scan(namespace: str, table: str, request: Request):
    body = await request.json()
    requested_format = body.get("requested-format", "file")
    print(f"DEBUG: REST Catalog PLANNING request for {namespace}.{table}. Format: {requested_format}")
    
    if requested_format != "arrow-flight":
        raise HTTPException(status_code=400, detail="This mock catalog only supports arrow-flight format")

    # Return a FlightScanTask pointing to our local Flight server.
    # The sample server uses the ticket content as the name of the file to load from 'data/'
    ticket = base64.b64encode(b"sample").decode("utf-8")
    endpoint = FlightEndpoint(
        ticket=ticket,
        locations=["grpc+tcp://localhost:8815"]
    )
    
    return {
        "status": "completed",
        "plan-id": str(uuid.uuid4()),
        "flight-scan-tasks": [
            {
                "task-id": "task-1",
                "endpoint": {
                    "ticket": ticket,
                    "locations": ["grpc+tcp://localhost:8815"]
                }
            }
        ]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8181)
