# Docker Compose networking

Avoid `network_mode: host`. Keep Compose's default bridge network or use a named network. Host mode shares the host's network namespace and leaves port-based service dashboards without mappings to discover.

- For traffic between services, use the Compose service name and container port. Publish only ports clients outside the network need.
- For local development, bind to loopback, e.g. `ports: ["127.0.0.1:8081:8080"]`. For LAN services, choose a binding reachable by the intended clients. Health checks inside the container use the container port (8080 here).
- During a migration, preserve client-facing ports. Check advertised URLs, trusted LAN subnets and multicast or broadcast discovery. Publishing a UDP port alone may leave discovery broken. Test direct access and any required discovery from a client.
- If a feature appears to require host mode, identify the specific requirement, explain the tradeoff and get explicit approval before using it.
