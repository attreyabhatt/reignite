"""Worked examples for clarifying plans and choosing how to stay in touch."""

from seoapp.organic_guides import build_guide


REVIEWED_ON = "2026-11-30"
CALL_SLUG = "how-to-ask-for-a-call-before-a-first-date"
DATE_OR_HANGOUT_SLUG = "how-to-ask-if-its-a-date"
STAY_ON_APP_SLUG = "what-to-say-when-a-match-asks-for-your-number"


DATING_GUIDES = {
    CALL_SLUG: build_guide(
        CALL_SLUG,
        "How to Ask for a Phone or Video Call Before a First Date",
        "Ask for a quick call before meeting with texts for suggesting a time, offering voice or video, and replying if your match prefers texting.",
        "dating",
        "Ask whether they would enjoy a short call and suggest a time. Try: 'Would you be up for a ten-minute call before we meet? I'm free around seven tomorrow.' If you are happy to keep texting, say that too.",
        [
            ("Ask for a short call", "One clear invitation is enough. If you already have a date planned, make it clear whether the call is optional or something you would like before meeting.", [
                ("You would like a voice call", "I've enjoyed chatting. Would you be up for a quick call tomorrow before we meet on Saturday?", "Mention the existing plan so the two invitations stay clear."),
                ("You prefer video before meeting", "I'd feel more comfortable having a short video call before we meet. Would you be open to that?", "Say what would help you feel comfortable and give them time to decide."),
            ]),
            ("Suggest a time and agree where to call", "Offer a time you can keep. If your app has a calling feature and you both want to use it, you can stay there without exchanging numbers.", [
                ("Name a time", "I'm free around seven tomorrow for a quick voice call. Would that work for you?", "A time is easier to accept or adjust than an open-ended invitation."),
                ("Ask which format they prefer", "I'm happy with voice or video. Which would you prefer?", "Ask only if both options work for you."),
            ]),
            ("Reply if they prefer texting", "Some people dislike calls or are busy when you ask. Decide whether you are comfortable keeping the date or would prefer to wait.", [
                ("You are happy to keep texting", "Sure, we can keep chatting here. See you Saturday!", "Accept their answer and confirm the plan if you still want to meet."),
                ("You want to wait before meeting", "I understand. A quick call first is important to me, so I'd rather hold off on meeting for now.", "Be direct about your own decision and leave them free to decline."),
            ]),
        ],
        [
            ("Arrange a quick voice call", "You: Up for a short call before Saturday? I'm free at seven tomorrow.\nThem: Could we do eight? I can do voice.\nYou: Eight works. Let's do voice.", "Agree the time and format in a few messages."),
            ("They would rather text", "You: Would you be up for a video call before coffee?\nThem: I'd rather keep texting for now.\nYou: That works for me. Looking forward to Saturday.", "Keep the original plan when you are comfortable with it."),
        ],
        ["Ask before calling. If they decline or leave the invitation unanswered, let it rest. A call is optional unless you decide you need it as a condition for meeting."],
        ["what-to-text-before-first-date", "how-to-confirm-a-date-over-text", STAY_ON_APP_SLUG],
        "ask_for_call", date_modified=REVIEWED_ON, sidebar_label="Ask for a Call",
        tool_link_label="Help me ask for a call",
    ),
    DATE_OR_HANGOUT_SLUG: build_guide(
        DATE_OR_HANGOUT_SLUG,
        "How to Ask if It's a Date or Just Hanging Out",
        "See what to text when an invitation could be a date or a friendly hangout. Ask directly, share what you'd prefer, and respond to their answer.",
        "dating",
        "Ask in plain language before you meet. Try: 'Coffee sounds fun. Are you thinking of it as a date or more of a friendly catch-up?' If you already know what you want, you can say so in the same text.",
        [
            ("Clarify an ambiguous invitation", "Start with the invitation they actually made. Coffee, dinner, or a one-on-one plan can mean different things to different people.", [
                ("A friend invites you to coffee", "I'd like to grab coffee. Just checking, did you mean it as a date or a catch-up?", "Give them two ordinary ways to answer."),
                ("Dinner plans are already set", "Quick question before Friday. Were you thinking of dinner as a date?", "You can clarify even after you've agreed to the time and place."),
            ]),
            ("Say how you'd like to meet", "Naming your preference can make the question easier to answer. If either is genuinely fine, you can say that too.", [
                ("You would like it to be a date", "I'd be interested in making it a date if you are. How did you have it in mind?", "You share your interest without assuming they feel the same."),
                ("You only want to meet as friends", "I'd enjoy hanging out as friends. Is that what you had in mind too?", "Say what you're comfortable agreeing to."),
            ]),
            ("Respond when they see it differently", "Once you know what they mean, decide whether the plan still works for you. A brief reply can accept it, change it, or end it politely.", [
                ("They meant a hangout and that's fine with you", "Thanks for clearing that up. A friendly catch-up sounds good. See you Friday.", "Keep the plan only if you're happy to meet on those terms."),
                ("You were hoping for a date", "Thanks for being clear. I was thinking of it as a date, so I'll sit this one out. Hope you have a good weekend.", "Decline the plan without asking them to reconsider."),
            ]),
        ],
        [
            ("You both mean a date", "Them: Want to check out the food market on Sunday?\nYou: I'd love to. Were you thinking of it as a date? I'd be up for that.\nThem: Yes, that's what I meant.\nYou: Great. Want to meet by the entrance at noon?", "Once the intent is clear, move on to the practical details."),
            ("You want different things", "Them: Want to grab dinner Friday?\nYou: Is that a date or a friendly catch-up? I'd prefer to keep it friendly.\nThem: I meant it as a date.\nYou: Thanks for telling me. I'll pass on dinner, then.", "You can decline even when you like the person."),
        ],
        ["If their answer is still vague, you can ask once more or skip the meetup. Agree to plans you're comfortable with even if the other person is unsure what to call them."],
        ["how-to-ask-her-out-over-text", "what-to-text-before-first-date", "how-to-confirm-a-date-over-text"],
        "clarify_date", date_modified=REVIEWED_ON, sidebar_label="Date or Hangout?",
        tool_link_label="Help me ask if it's a date",
    ),
    STAY_ON_APP_SLUG: build_guide(
        STAY_ON_APP_SLUG,
        "What to Say When a Match Asks for Your Number",
        "Want to keep chatting on the dating app? See how to say so when a match asks for your number, offers theirs, or keeps pressing after you decline.",
        "dating",
        "If you'd like to keep chatting on the app, say so directly. Try: 'I've enjoyed talking with you. I'd prefer to keep chatting here for now.' You can leave it there, even if they offer their number first.",
        [
            ("You like the match and want to keep chatting here", "Acknowledge the request and name where you're happy to talk. Add a timing detail only if you actually want to revisit the question.", [
                ("They ask for your number", "I'm enjoying chatting with you. I'd rather keep talking here for now.", "You make your interest and your preference clear in the same message."),
                ("They offer their number first", "Thanks! I prefer to stay on the app for now. Shall we keep chatting here?", "You can accept the gesture without sending a text to their number."),
            ]),
            ("Give a clear no when you want to", "You can decline to share your number and still make plans on the app. You can also end the exchange if you no longer want to keep talking.", [
                ("Keep the plans on the app", "I don't share my number this early. We can sort out the coffee plans here.", "Offer an option that works for you."),
                ("You want to end the chat", "I'm going to leave it here. Thanks for chatting, and take care.", "Close the conversation if you no longer want to continue it."),
            ]),
            ("They ask again after you've answered", "You can repeat your boundary once or leave the conversation. A brief reply is enough.", [
                ("They say they rarely check the app", "I understand. I'm only comfortable chatting here. If that doesn't work for you, I understand that too.", "Acknowledge their preference while keeping yours clear."),
                ("They keep insisting", "I've already said I'm keeping the chat here. I'm going to end the conversation now.", "A clear closing gives you a way to disengage."),
            ]),
        ],
        [
            ("Keep chatting in the app", "Them: Should we swap numbers?\nYou: I'd rather keep chatting here for now, if that works for you.\nThem: Sure. Coffee Saturday?\nYou: Saturday works. Shall we pick a place here?", "Staying on the app can still leave room to make plans."),
            ("They keep pushing to switch", "Them: Come on, just send your number.\nYou: I'm happy to chat here. I don't want to switch.\nThem: Why are you making this difficult?\nYou: I'm going to leave it here. Take care.", "You can close the chat when your answer keeps getting challenged."),
        ],
        ["Only promise to share your number later if you mean it. If the messages become unwanted, you can stop responding and use the app's blocking or reporting tools where available."],
        [CALL_SLUG, "what-to-text-before-first-date", "how-to-end-a-text-conversation", "how-to-ask-for-number-tinder"],
        "stay_on_app", date_modified=REVIEWED_ON, sidebar_label="Stay on the App",
        tool_link_label="Help me reply without sharing my number",
    ),
}


DATING_GUIDE_INCOMING_LINKS = {
    "what-to-text-before-first-date": [CALL_SLUG, DATE_OR_HANGOUT_SLUG],
    "how-to-ask-her-out-over-text": [DATE_OR_HANGOUT_SLUG],
    "how-to-confirm-a-date-over-text": [CALL_SLUG],
    "what-to-text-after-getting-her-number": [STAY_ON_APP_SLUG],
    "how-to-ask-for-number-tinder": [STAY_ON_APP_SLUG],
}
