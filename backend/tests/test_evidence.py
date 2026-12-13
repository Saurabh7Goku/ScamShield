from app.evidence import extract_evidence, registrable_domain


def test_upi_not_confused_with_email():
    e = extract_evidence("Pay to hr.jobs@okaxis or mail priya@gmail.com")
    assert e.upi_ids == ["hr.jobs@okaxis"]
    assert e.emails == ["priya@gmail.com"]


def test_upi_at_sentence_end():
    assert extract_evidence("Send it to hr.pay@ybl. Thanks").upi_ids == ["hr.pay@ybl"]


def test_indian_phones_including_masked():
    e = extract_evidence("Call +91 98765 43210 or 98xxxxxx10. Order no 1234567890123.")
    assert "+91 98765 43210" in e.phones and "98xxxxxx10" in e.phones
    assert not any("1234567890123" in p for p in e.phones)


def test_links_and_bare_domains():
    e = extract_evidence("Apply at https://amaz0n-careers.in/apply or visit tcs-hiring.online today")
    assert "https://amaz0n-careers.in/apply" in e.links
    assert "tcs-hiring.online" in e.links


def test_domains_collected_from_emails_and_links():
    e = extract_evidence("Write to hr@deloitte-india-jobs.com, see http://www.Infosys.com/careers")
    assert e.domains == ["deloitte-india-jobs.com", "infosys.com"]


def test_amounts():
    assert extract_evidence("fee of Rs. 1,499 and ₹ 500 more").amounts == ["Rs. 1,499", "₹ 500"]


def test_no_duplicates():
    e = extract_evidence("a@gmail.com and again a@gmail.com")
    assert e.emails == ["a@gmail.com"]


def test_registrable_domain():
    assert registrable_domain("careers.amazon.in") == "amazon.in"
    assert registrable_domain("mail.tcs.co.in") == "tcs.co.in"
