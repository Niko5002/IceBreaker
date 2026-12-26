import os
import requests
from dotenv import load_dotenv

load_dotenv()


class ProfileNotFoundError(ValueError):
    """Raised when the lookup worked but returned no LinkedIn profile data."""


class LinkedInServiceError(RuntimeError):
    """Raised when the LinkedIn data service itself fails (key, quota, outage)."""


def scrape_linkedin_profile(linkedin_profile_url: str, mock: bool = False):
    """scrape information from LinkedIn profiles,
    Manually scrape the information from the LinkedIn profile"""

    if mock:
        linkedin_profile_url = "https://gist.githubusercontent.com/emarco177/859ec7d786b45d8e3e3f688c6c9139d8/raw/32f3c85b9513994c572613f2c8b376b633bfc43f/eden-marco-scrapin.json"
        response = requests.get(
            linkedin_profile_url,
            timeout=10,
        )
    else:
        api_endpoint = "https://api.scrapin.io/enrichment/profile"
        params = {
            "apikey": os.environ["SCRAPIN_API_KEY"],
            "linkedInUrl": linkedin_profile_url,
        }
        try:
            response = requests.get(
                api_endpoint,
                params=params,
                timeout=10,
            )
        except requests.exceptions.RequestException as err:
            # The original error contains the URL with the API key, so drop it
            raise LinkedInServiceError(
                f"LinkedIn data service could not be reached ({type(err).__name__})"
            ) from None

    try:
        data = response.json().get("person")
    except requests.exceptions.JSONDecodeError as err:
        raise LinkedInServiceError(
            f"LinkedIn data service returned an unreadable response "
            f"(HTTP status {response.status_code})"
        ) from err

    if not data:
        if response.status_code in (401, 402, 403, 429) or response.status_code >= 500:
            raise LinkedInServiceError(
                f"LinkedIn data service failed (HTTP status {response.status_code})"
            )
        raise ProfileNotFoundError(
            f"No LinkedIn profile data returned for {linkedin_profile_url!r} "
            f"(HTTP status {response.status_code})"
        )

    data = {
        k: v
        for k, v in data.items()
        if v not in ([], "", "", None) and k not in ["certifications"]
    }

    return data


if __name__ == "__main__":
    print(
        scrape_linkedin_profile(
            linkedin_profile_url="https://www.linkedin.com/in/eden-marco/"
        ),
    )
