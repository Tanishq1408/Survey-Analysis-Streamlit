"""Support resources shown in the self-check and on the Resources page.

IMPORTANT: confirm every number and link with SMO HR before any pilot. Numbers change.
"""

COMPANY_SLOT = ("Your employer's own support contact (employee assistance programme, company doctor, "
                "works council contact): **to be added by SMO HR before launch.**")

RESOURCES = [
    {"region": "Germany", "name": "Telefonseelsorge (free, 24/7, anonymous)",
     "contact": "0800 111 0 111  ·  0800 111 0 222", "url": "https://www.telefonseelsorge.de"},
    {"region": "Germany / EU", "name": "Emergency services", "contact": "112", "url": ""},
    {"region": "United Kingdom", "name": "Samaritans (free, 24/7)", "contact": "116 123", "url": "https://www.samaritans.org"},
    {"region": "United States", "name": "988 Suicide & Crisis Lifeline", "contact": "Call or text 988", "url": "https://988lifeline.org"},
    {"region": "Worldwide", "name": "Find a helpline in your country", "contact": "", "url": "https://findahelpline.com"},
]
