"""Scams that don't ask for money in the first message."""
import pytest

from app.rules import run_rules


def ids(text):
    return {h.id for h in run_rules(text)}


@pytest.mark.parametrize("text,expected", [
    ("Receive client payments into your personal bank account and transfer the funds to our partner accounts. Keep 8% commission.", "money_mule"),
    ("Payment processing assistant internship, work from home", "money_mule"),
    ("Please open a new current account for company transactions", "money_mule"),
    ("Download the HR app from this link: flipkart-hr.apk", "device_takeover"),
    ("Install AnyDesk so our HR can verify your documents", "device_takeover"),
    ("Scan the QR code to receive your first stipend", "qr_receive"),
    ("Enter your UPI PIN to receive the joining bonus", "qr_receive"),
    ("Travel on tourist visa, work visa will be done after joining", "tourist_visa_work"),
    ("Hiring data entry operators for Bangkok, Thailand. Free air ticket.", "overseas_job"),
    ("Login with your Gmail account to view your offer letter", "credential_phish"),
    ("We will send you a cheque to buy the laptop from our approved vendor", "fake_cheque"),
    ("Work from home as a package handler: receive parcels and reship them", "parcel_reshipping"),
    ("Your interview will be conducted on Telegram chat with our HR", "chat_interview"),
    ("Earn by rating hotels on Google Maps, 10 minutes a day", "task_scam"),
    ("Subscribe to YouTube channels and get paid", "task_scam"),
    ("We found your resume on Naukri. Reply YES if interested", "unsolicited"),
    ("Ghar baithe kamaye ₹3000 roz", "unrealistic_pay"),
    ("Earn ₹3,000–₹8,000 per day part time", "unrealistic_pay"),
    ("Join here t.me/+abc123", "messaging_only"),
    ("Send a selfie holding your PAN card", "personal_data"),
])
def test_broad_scam_rules(text, expected):
    assert expected in ids(text)


@pytest.mark.parametrize("text", [
    "Your interview with our panel is scheduled on Microsoft Teams video at 11 AM.",
    "Your salary will be credited to your bank account on the last working day of each month.",
    "Please download the offer letter from the Infosys candidate portal.",
    "Our Singapore office handles client delivery for South-East Asia accounts.",
])
def test_genuine_phrases_stay_clean(text):
    assert ids(text) == set()
