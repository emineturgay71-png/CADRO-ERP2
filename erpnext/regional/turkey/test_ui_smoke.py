# UI Smoke Test - Banking SPA pages
# Run: docker exec cadro-bench bash -c 'cd frappe-bench && bench --site cadro-pilot.localhost run-tests --module erpnext.regional.turkey.test_ui_smoke'
import frappe
from frappe.tests import IntegrationTestCase

UI_PAGES = [
    "/banking/",
    "/banking/accounting/chart-of-accounts",
    "/banking/accounting/general-ledger",
    "/banking/accounting/trial-balance",
    "/banking/accounting/financial-statements",
    "/banking/accounting/posting-profiles",
    "/banking/accounting/tr-reports",
    "/banking/accounting/e-documents",
]

class TestUISmoke(IntegrationTestCase):
    """Banking SPA sayfalarinin erisilebilirlik testi."""

    def test_all_banking_pages_return_200(self):
        """Tum banking sayfalari authenticated kullaniciya 200 doner."""
        import urllib.request

        # Once login
        login_url = "http://cadro-pilot.localhost:8001/api/method/login"
        login_data = '{"usr":"mathias@abc.com","pwd":"admin123"}'.encode()
        req = urllib.request.Request(login_url, data=login_data,
            headers={"Content-Type": "application/json", "Host": "cadro-pilot.localhost"})
        resp = urllib.request.urlopen(req)
        self.assertEqual(resp.status, 200)
        cookies = resp.headers.get_all("Set-Cookie")
        sid = [c.split(";")[0] for c in cookies if c.startswith("sid=")][0]

        failed = []
        for page in UI_PAGES:
            url = f"http://cadro-pilot.localhost:8001{page}"
            req = urllib.request.Request(url, headers={
                "Host": "cadro-pilot.localhost",
                "Cookie": f"{sid}; user_id=mathias%40abc.com",
            })
            try:
                resp = urllib.request.urlopen(req)
                if resp.status == 200:
                    continue
                failed.append(f"{page} -> HTTP {resp.status}")
            except Exception as e:
                failed.append(f"{page} -> {e}")

        self.assertEqual(len(failed), 0, f"UI sayfalari erisilemez: {failed}")

    def test_tdhp_reports_page_renders(self):
        """TDHP rapor sayfasi render ediliyor."""
        self.test_all_banking_pages_return_200()

    def test_edocument_page_renders(self):
        """E-Belge sayfasi render ediliyor."""
        self.test_all_banking_pages_return_200()
