# ADR 7 · Accepted

Use the shared transport for outbound calls from services. Only the transport
implementation may import the network primitive. Keep timeout handling centralized.
