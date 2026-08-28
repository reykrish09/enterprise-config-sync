import requests
import yaml
import logging
import time
from jsonschema import validate, ValidationError


# -------------------------------------------------
# Logging configuration
# -------------------------------------------------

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

    try:
        config = response_a.json()

    except requests.exceptions.JSONDecodeError:
        logger.error("Platform A returned invalid JSON")
        raise SystemExit(1)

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
#         with retry logic
# -------------------------------------------------

max_retries = 3

for attempt in range(1, max_retries + 1):

    try:
        response_b = requests.post(
            platform_b_url,
            json=payload,
            timeout=request_timeout
        )

        # Authentication failures
        if response_b.status_code == 401:
            logger.error("Authentication failed: Unauthorized")
            raise SystemExit(1)

        elif response_b.status_code == 403:
            logger.error("Authentication failed: Forbidden")
            raise SystemExit(1)

        # Temporary server failures - retry
        elif response_b.status_code in [500, 502, 503, 504]:

            logger.warning(
                f"Temporary server error {response_b.status_code}. "
                f"Attempt {attempt}/{max_retries}"
            )

            if attempt < max_retries:
                logger.info("Retrying in 2 seconds...")
                time.sleep(2)
                continue

            logger.error("Maximum retries reached")
            raise SystemExit(1)

        # Other HTTP errors
        response_b.raise_for_status()

        # Request successful
        break

    except requests.exceptions.Timeout:

        logger.warning(
            f"Platform B request timed out. "
            f"Attempt {attempt}/{max_retries}"
        )

        if attempt < max_retries:
            logger.info("Retrying in 2 seconds...")
            time.sleep(2)
            continue

        logger.error("Maximum retries reached after timeout")
        raise SystemExit(1)

    except requests.exceptions.ConnectionError as error:

        logger.warning(
            f"Platform B connection failed. "
            f"Attempt {attempt}/{max_retries}: {error}"
        )

        if attempt < max_retries:
            logger.info("Retrying in 2 seconds...")
            time.sleep(2)
            continue

        logger.error("Maximum retries reached after connection failure")
        raise SystemExit(1)

    except requests.exceptions.RequestException as error:
        logger.error(f"Platform B sync failed: {error}")
        raise SystemExit(1)


# -------------------------------------------------
# Step 5: Verify success
# -------------------------------------------------

if response_b.status_code in [200, 201]:

    try:
        response_data = response_b.json()

    except requests.exceptions.JSONDecodeError:
        logger.error("Platform B returned invalid JSON")
        raise SystemExit(1)

    logger.info("Configuration synced successfully")
    logger.info(f"Platform B response: {response_data}")

else:
    logger.error(
        f"Unexpected Platform B status: "
        f"{response_b.status_code}"
    )

    raise SystemExit(1)
