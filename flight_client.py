import pyarrow.flight as flight
import pyarrow as pa

def test_flight_server():
    client = flight.FlightClient("grpc+tcp://localhost:8815")
    
    print("--- Requesting Full Data ---")
    options = flight.FlightCallOptions(headers=[(b'x-data-mode', b'full')])
    ticket = flight.Ticket(b"ticket")
    reader = client.do_get(ticket, options)
    full_table = reader.read_all()
    print(f"Full table rows: {full_table.num_rows}")
    print(full_table.to_pandas())

    print("\n--- Requesting Partial Data ---")
    options = flight.FlightCallOptions(headers=[(b'x-data-mode', b'partial')])
    reader = client.do_get(ticket, options)
    partial_table = reader.read_all()
    print(f"Partial table rows: {partial_table.num_rows}")
    print(partial_table.to_pandas())

if __name__ == "__main__":
    test_flight_server()
