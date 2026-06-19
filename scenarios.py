"""
10 unique evaluation scenarios. Each has:
  - intent, facts, tone  (the model inputs)
  - reference            (the Human Reference Email = the ideal output)

The reference emails are what the deterministic Structure & Conciseness metric
compares length against, and they document the intended quality bar.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Scenario:
    id: str
    intent: str
    facts: list[str]
    tone: str
    reference: str


SCENARIOS: list[Scenario] = [
    Scenario(
        id="S01",
        intent="Follow up after a sales meeting",
        facts=[
            "We met on Tuesday to discuss the analytics platform",
            "Attaching the pricing sheet they asked for",
            "Offering a 30-minute technical demo next week",
        ],
        tone="professional",
        reference="""Hi Daniel,

Thank you for taking the time to meet on Tuesday to discuss our analytics platform. It was a productive conversation, and I appreciated your team's questions.

As promised, I've attached the pricing sheet you asked for. To help your engineers dig into the details, I'd also be glad to set up a 30-minute technical demo next week.

Just let me know a day and time that works, and I'll get it on the calendar.

Best regards,
Sarah""",
    ),
    Scenario(
        id="S02",
        intent="Request detailed requirements for a proposal",
        facts=[
            "We need the project scope and target launch date",
            "Need to know the approximate budget range",
            "Aiming to send a full proposal within five business days of receiving these",
        ],
        tone="formal",
        reference="""Dear Mr. Okafor,

Thank you for inviting us to submit a proposal. To ensure our recommendation is accurate and tailored to your needs, I would be grateful if you could share a few details.

Specifically, we need the project scope and your target launch date, along with an approximate budget range so we can scope the work appropriately.

Once we receive this information, we will deliver a complete proposal within five business days.

Yours sincerely,
Helena Marsh""",
    ),
    Scenario(
        id="S03",
        intent="Apologize for a shipping delay and offer a remedy",
        facts=[
            "Order #48213 was delayed by a warehouse issue",
            "It will now ship Friday and arrive early next week",
            "Offering a 15% discount on the next order as an apology",
        ],
        tone="empathetic",
        reference="""Hi Marcus,

I'm sorry for the delay with your order #48213. A warehouse issue held things up, and I know that's frustrating when you're expecting a delivery.

Here's where things stand: your order will ship this Friday and should arrive early next week. To make up for the inconvenience, I've added a 15% discount to your next order.

Thank you for your patience, and please reach out if there's anything else I can do.

Warm regards,
Lena""",
    ),
    Scenario(
        id="S04",
        intent="Notify the team of an urgent production outage and next steps",
        facts=[
            "The checkout service has been down since 9:15 AM",
            "Engineering is on an active incident bridge now",
            "Next update will be sent within 30 minutes",
        ],
        tone="urgent",
        reference="""Team,

We have an active outage: the checkout service has been down since 9:15 AM. This is our top priority right now.

Engineering is already on an incident bridge working the problem. Please hold all non-critical deploys until we give the all-clear.

I'll send the next update within 30 minutes, sooner if anything changes.

Thanks,
Raj""",
    ),
    Scenario(
        id="S05",
        intent="Invite a colleague to speak at an internal lunch-and-learn",
        facts=[
            "The session is on Thursday the 14th at noon",
            "We'd like a 20-minute talk on their recent migration project",
            "Lunch will be provided for attendees",
        ],
        tone="casual",
        reference="""Hey Priya,

Would you be up for speaking at our lunch-and-learn on Thursday the 14th at noon? We'd love a 20-minute talk on your recent migration project — people have been asking about how you pulled it off.

Lunch is on us for everyone who comes, so it should be a relaxed crowd.

Let me know if you're in and I'll save you the slot!

Cheers,
Tom""",
    ),
    Scenario(
        id="S06",
        intent="Decline a partnership offer while staying cordial",
        facts=[
            "We're focusing on our core product this year",
            "Their audience overlap looked promising",
            "Open to revisiting the idea in 2026",
        ],
        tone="professional",
        reference="""Dear Aisha,

Thank you for thinking of us for a partnership — I genuinely enjoyed learning about what you're building, and the overlap in our audiences looked promising.

After some discussion, we've decided to concentrate fully on our core product this year, so we won't be able to take this forward right now.

That said, I'd be glad to revisit the idea in 2026 if the timing works better for both of us. Wishing you the best in the meantime.

Best regards,
Daniel""",
    ),
    Scenario(
        id="S07",
        intent="Chase an overdue invoice without damaging the relationship",
        facts=[
            "Invoice #2207 for $4,800 was due on the 1st",
            "It may simply have been missed",
            "Asking for payment or a status update by Friday",
        ],
        tone="polite but firm",
        reference="""Hi Gabriel,

I hope you're doing well. I wanted to flag that invoice #2207 for $4,800 was due on the 1st and is now showing as outstanding.

I expect this may have simply slipped through — it happens. Could you let me know the status, or arrange payment, by this Friday?

Happy to resend the invoice or sort out any questions. Thanks for taking care of it.

Best,
Nadia""",
    ),
    Scenario(
        id="S08",
        intent="Welcome a new hire before their first day",
        facts=[
            "Their start date is Monday, and they should arrive at 9:30 AM",
            "Ask them to bring photo ID for building access",
            "Their buddy for the first week is Jordan",
        ],
        tone="warm",
        reference="""Hi Sofia,

Welcome to the team — we're really excited you're joining us! I wanted to share a few details before your first day.

We'll see you Monday at 9:30 AM. Please bring a photo ID so we can get your building access set up smoothly. To help you settle in, Jordan will be your buddy for the first week and can answer any questions big or small.

Can't wait to have you on board. See you Monday!

Warmly,
Chris""",
    ),
    Scenario(
        id="S09",
        intent="Ask for customer feedback after a support ticket was resolved",
        facts=[
            "Their ticket about login errors was resolved yesterday",
            "There's a 2-minute survey linked below",
            "Feedback directly shapes our roadmap",
        ],
        tone="friendly",
        reference="""Hi Omar,

Glad we could get the login errors on your account sorted out yesterday! I wanted to make sure everything is now working smoothly on your end.

If you have a moment, we'd really value your thoughts — there's a quick 2-minute survey linked below. Your feedback genuinely shapes what we build next, so it goes a long way.

Thanks again, and don't hesitate to reach out if anything else comes up.

Cheers,
The Support Team""",
    ),
    Scenario(
        id="S10",
        intent="Reschedule a client call and propose new times",
        facts=[
            "A conflict came up with our original Wednesday 2 PM slot",
            "Proposing Thursday at 11 AM or Friday at 3 PM instead",
            "The agenda stays the same: reviewing the Q3 results",
        ],
        tone="professional",
        reference="""Hi Eleanor,

I'm sorry for the short notice, but a conflict has come up with our original Wednesday 2 PM call and I need to move it.

Would Thursday at 11 AM or Friday at 3 PM work for you instead? The agenda is unchanged — we'll still be reviewing the Q3 results together.

Let me know which slot suits you best, and I'll send an updated invite right away.

Best regards,
Victor""",
    ),
]


def get_scenarios() -> list[Scenario]:
    return SCENARIOS
