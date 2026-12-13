from app.brands import check_impersonation, claimed_company
from app.evidence import extract_evidence


def run(text):
    return check_impersonation(text, extract_evidence(text))


def ids(text):
    return {h.id for h in run(text)}


def test_brand_with_free_email_is_impersonation():
    t = "Selected for Amazon internship. Contact amazon.hr.jobs@gmail.com"
    hits = run(t)
    imp = next(h for h in hits if h.id == "impersonation")
    assert "Amazon" in imp.title and t[imp.start:imp.end].lower() == "amazon"


def test_official_domain_is_fine():
    assert ids("Infosys internship offer. Reply to careers@infosys.com") == set()


def test_official_subdomain_is_fine():
    assert ids("Apply on the TCS portal https://ibegin.tcs.com/iBegin/") == set()


def test_no_contact_info_means_no_verdict():
    assert ids("You are selected for a Wipro internship.") == set()


def test_lookalike_domain_with_digit_swap():
    assert "lookalike_domain" in ids("Apply at https://amaz0n-careers.in/apply now")


def test_lookalike_domain_with_brand_inside():
    hits = run("Write to hr@deloitte-india-jobs.com")
    look = next(h for h in hits if h.id == "lookalike_domain")
    assert look.evidence == "deloitte-india-jobs.com"


def test_government_claim_needs_gov_domain():
    assert "impersonation" in ids("Indian Railways recruitment 2026. Apply at railway-bharti.online")
    assert ids("Indian Railways recruitment. Apply at https://indianrailways.gov.in") == set()


def test_payment_apps_are_not_brands():
    assert claimed_company("Pay via PhonePe or Paytm") is None


def test_claimed_company_first_mention():
    assert claimed_company("Offer from Deloitte India, a Big Four firm") == "Deloitte"
