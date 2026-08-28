import requests
import yaml
import logging
from jsonschema import validate, ValidationError


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("config_sync.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


# -------------------------------------------------
# Load external configuration
# -------------------------------------------------

with open("config.yml", "r") as file:
    app_config = yaml.safe_load(file)
platform_a_url = app_config["platform_a_url"]
platform_b_url = app_config["platform_b_url"]
target_environment = app_config["target_environment"]
request_timeout = app_config["timeout"]


# -------------------------------------------------
# Step 1: Get configuration from Platform A
# -------------------------------------------------

try:
    response_a = requests.get(
        platform_a_url,
        timeout=request_timeout
    )

    response_a.raise_for_status()
    config = response_a.json()

    logger.info("Platform A configuration retrieved successfully")

except requests.exceptions.Timeout:
    logger.error("Platform A request timed out")
    raise SystemExit(1)

except requests.exceptions.RequestException as error:
    logger.error(f"Platform A request failed: {error}")
    raise SystemExit(1)


# -------------------------------------------------
# Step 2: Validate Platform A JSON schema
# -------------------------------------------------

config_schema = {
    "type": "object",
    "required": ["userId", "id", "title", "body"],
    "properties": {
        "userId": {
            "type": "integer"
        },
        "id": {
            "type": "integer"
        },
        "title": {
            "type": "string"
        },
        "body": {
            "type": "string"
        }
    }
}

try:
    validate(
        instance=config,
        schema=config_schema
    )

    logger.info("JSON Schema validation: PASSED")

except ValidationError as error:
    logger.error("JSON Schema validation: FAILED")
    logger.error(f"Validation error: {error.message}")
    raise SystemExit(1)


# -------------------------------------------------
# Step 3: Transform Platform A data
#         into Platform B format
# -------------------------------------------------

payload = {
    "serviceName": config["title"],
    "targetEnvironment": target_environment,
    "requestTimeout": config["userId"],
    "description": config["body"]
}

logger.info("Platform A data transformed to Platform B format")


# -------------------------------------------------
# Step 4: Send configuration to Platform B
# -------------------------------------------------

try:
    response_b = requests.post(
        platform_b_url,
        json=payload,
        timeout=request_timeout
    )

    response_b.raise_for_status()

except requests.exceptions.Timeout:
    logger.error("Platform B request timed out")
    raise SystemExit(1)

except requests.exceptions.RequestException as error:
    logger.error(f"Platform B sync failed: {error}")
    raise SystemExit(1)


# -------------------------------------------------
# Step 5: Verify success
# -------------------------------------------------

if response_b.status_code == 201:
    logger.info("Configuration synced successfully")
    logger.info(f"Platform B response: {response_b.json()}")

else:
    logger.error(
        f"Unexpected Platform B status: "
        f"{response_b.status_code}"
    )
    raise SystemExit(1)