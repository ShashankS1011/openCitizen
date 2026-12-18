#pragma once

// Spoken by the resident. Keep questions, names, prices and captions out
// of the voice banks so each take can be heard in any settlement.
namespace SpaceCalls
{
inline constexpr const TCHAR* Exchange[] = {
	TEXT("Here, take my direct line. Call me if you lose your way."),
	TEXT("I'd like that. There, you should have my number now."),
	TEXT("Sure. Give me a shout when you're back in town.")
};
inline constexpr const TCHAR* Answer[] = {
	TEXT("Oh, hey. Can you hear me all right?"),
	TEXT("Hey, it's you! I've got a minute. What's up?"),
	TEXT("Go ahead, I'm listening."),
	TEXT("Got you loud and clear. What do you need?"),
	TEXT("Well, look who's calling. How have you been?")
};
inline constexpr const TCHAR* Courier = TEXT("Hey, thanks again for making that delivery. What's going on?");
inline constexpr const TCHAR* OnDuty = TEXT("I'm tied up here. Drop by if you're passing.");
inline constexpr const TCHAR* NextDoor = TEXT("Turn around and give me a wave. I'm right here.");
inline constexpr const TCHAR* Near = TEXT("Give me a second. There. You should have a route straight to me.");
inline constexpr const TCHAR* Far = TEXT("Here's my address. Call me again when you're nearby.");
inline constexpr const TCHAR* Missed = TEXT("I can't find a clear way through. Try me from the street.");
inline constexpr const TCHAR* Leaving[] = {
	TEXT("Stay right there. I'll come to you."),
	TEXT("I can see where you are. Give me a minute to get there.")
};
inline constexpr const TCHAR* Waiting = TEXT("I found the spot. I'll wait here a minute.");
inline constexpr const TCHAR* Arrived[] = {
	TEXT("There you are. What did you want to talk about?"),
	TEXT("Hey! Much better than talking on that thing, isn't it?")
};
inline constexpr const TCHAR* Already = TEXT("I'm still on my way. Meet me where you called from.");
inline constexpr const TCHAR* Off = TEXT("Something came up. I'll have to catch you later.");
inline constexpr const TCHAR* Shift[] = {
	TEXT("Just listening to the freighters come in. I can tell who's flying by how late they cut the engines."),
	TEXT("A kid asked me if the stars make any noise. I've been thinking about it all morning."),
	TEXT("Someone keeps borrowing my good boots. I know who. I'm waiting to see how long they'll keep it up."),
	TEXT("I've got half a day off coming. Just trying to decide what to do with it."),
	TEXT("You know that feeling, when the lift stops just shy of your floor? That's my day so far."),
	TEXT("I've just had a message from home. Everyone's doing well. I needed that."),
	TEXT("I missed my break, but somebody left me a hot drink. That was kind of them."),
	TEXT("I caught myself humming the docking chime. I think I need a holiday.")
};
inline constexpr const TCHAR* Short = TEXT("They're paying over the odds for this. Check the price again when you land.");
inline constexpr const TCHAR* Cheap = TEXT("There's a good price on this if you've got room in the hold.");
inline constexpr const TCHAR* Flat = TEXT("Pretty quiet today. Nothing I'd make a special trip for.");
inline constexpr const TCHAR* Vacant = TEXT("The board's quiet right now. Try me again later.");
inline constexpr const TCHAR* Lead = TEXT("This one's still up. You'll have to ask at the desk if you want it.");
}

