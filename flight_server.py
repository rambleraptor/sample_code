import pyarrow as pa
import pyarrow.flight as flight
import pyarrow.parquet as pq
import os

class HeaderCaptureMiddleware(flight.ServerMiddleware):
    def __init__(self, headers):
        super().__init__()
        self.headers = headers

    def sending_headers(self):
        return {}

    def call_completed(self, exception):
        pass

class HeaderCaptureMiddlewareFactory(flight.ServerMiddlewareFactory):
    def start_call(self, info, headers):
        return HeaderCaptureMiddleware(headers)

class SampleFlightServer(flight.FlightServerBase):
    def __init__(self, host="localhost", port=8815, **kwargs):
        location = f"grpc+tcp://{host}:{port}"
        # Register the middleware factory
        middleware = {"header_capture": HeaderCaptureMiddlewareFactory()}
        super(SampleFlightServer, self).__init__(location, middleware=middleware, **kwargs)
        self.data_path = 'data/sample.parquet'

    def do_get(self, context, ticket):
        print(f"DEBUG: Flight Server received do_get for ticket: {ticket.ticket.decode('utf-8')}")
        # Retrieve the middleware instance
        middleware = context.get_middleware("header_capture")
        headers = middleware.headers
        
        mode = 'full'
        if 'x-data-mode' in headers:
            mode_bytes = headers['x-data-mode'][0]
            mode = mode_bytes.decode('utf-8') if isinstance(mode_bytes, bytes) else mode_bytes

        table = pq.read_table(self.data_path)
        
        if mode == 'partial':
            # Return only the first 5 rows for 'partial'
            table = table.slice(0, 5)
        
        return flight.RecordBatchStream(table)

    def list_flights(self, context, criteria):
        descriptor = flight.FlightDescriptor.for_path(self.data_path)
        endpoints = [flight.FlightEndpoint(b"ticket", [self.location])]
        return [flight.FlightInfo(pa.schema([
            ('id', pa.int64()),
            ('name', pa.string()),
            ('value', pa.int64())
        ]), descriptor, endpoints, -1, -1)]

if __name__ == "__main__":
    server = SampleFlightServer()
    print("Flight server started on grpc+tcp://localhost:8815")
    server.serve()
