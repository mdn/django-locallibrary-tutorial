
import argparse
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--login-path", required=True)
    parser.add_argument("--target-path", required=True)
    parser.add_argument("--username", default="")
    parser.add_argument("--password", default="")
    parser.add_argument(
        "--screenshot-dir",
        default="artifacts/e2e/screenshots",
    )
    args = parser.parse_args()

    screenshot_dir = Path(args.screenshot_dir)
    page = None

    expectations = {
        "public_homepage": {"status": 200, "title": "Local Library"},
        "anonymous_my_borrowed": {"redirect": "/accounts/login/"},
        "member_my_borrowed": {"status": 200, "h1": "Borrowed books"},
        "member_all_borrowed": {"status": 403},
        "librarian_all_borrowed": {
            "status": 200,
            "h1": "All Borrowed Books",
        },
    }

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        try:
            page = browser.new_page()

            if args.username:
                page.goto(args.base_url + args.login_path)
                page.locator('input[name="username"]').fill(args.username)
                page.locator('input[name="password"]').fill(args.password)
                page.locator('input[type="submit"]').click()
                page.locator("#logout-form").wait_for(state="visible")

            response = page.goto(args.base_url + args.target_path)

            result = {
                "scenario": args.scenario,
                "status": response.status if response else None,
                "url": page.url,
                "title": page.title(),
                "h1": (
                    page.locator("h1").first.inner_text()
                    if page.locator("h1").count()
                    else None
                ),
            }

            expected = expectations[args.scenario]

            if "status" in expected:
                assert result["status"] == expected["status"], (
                    f"Expected status {expected['status']}, "
                    f"got {result['status']}"
                )

            if "title" in expected:
                assert result["title"] == expected["title"], (
                    f"Expected title {expected['title']!r}, "
                    f"got {result['title']!r}"
                )

            if "h1" in expected:
                assert result["h1"] == expected["h1"], (
                    f"Expected heading {expected['h1']!r}, "
                    f"got {result['h1']!r}"
                )

            if "redirect" in expected:
                assert expected["redirect"] in result["url"], (
                    f"Expected redirect containing {expected['redirect']!r}, "
                    f"got {result['url']!r}"
                )

            screenshot_dir.mkdir(parents=True, exist_ok=True)
            screenshot_path = (
                screenshot_dir / f"{args.scenario}-passed.png"
            )

            page.screenshot(
                path=str(screenshot_path),
                full_page=True,
            )

            result["screenshot"] = str(screenshot_path)

            print(json.dumps(result))


        except Exception as exc:
            if page is not None:
                try:
                    screenshot_dir.mkdir(parents=True, exist_ok=True)
                    screenshot_path = (
                        screenshot_dir / f"{args.scenario}-failure.png"
                    )
                    page.screenshot(
                        path=str(screenshot_path),
                        full_page=True,
                    )
                    print(
                        f"Failure screenshot: {screenshot_path}",
                        file=sys.stderr,
                    )
                except Exception as screenshot_exc:
                    print(
                        f"Screenshot capture failed: {screenshot_exc}",
                        file=sys.stderr,
                    )

            print(
                f"Browser scenario '{args.scenario}' failed: {exc}",
                file=sys.stderr,
            )
            raise

        finally:
            browser.close()


if __name__ == "__main__":
    main()
