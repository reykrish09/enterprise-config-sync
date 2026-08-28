\# Enterprise Configuration Sync



This project synchronizes configuration data between two enterprise platforms using REST APIs.



\## Flow



Platform A

→ GET configuration

→ JSON schema validation

→ Transform data

→ POST to Platform B

→ Log results



\## Technologies



\- Python

\- REST APIs

\- JSON

\- YAML

\- JSON Schema

\- Requests

\- Logging



\## Run



pip install -r requirements.txt



python config\_sync.py

\## Validation



The sync workflow validates Platform A configuration using JSON Schema before sending data to Platform B.

