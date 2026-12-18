#pragma once

namespace SpaceDayTrip
{
namespace Lines
{
inline constexpr const TCHAR* Accept[] = {
	TEXT("The window seat? Give me a minute. I'll meet you by the ramp."),
	TEXT("I'd love to. Let me put my things away. I'll walk over."),
	TEXT("You're serious? All right. But you've got to bring me back before my shift.")
};
inline constexpr const TCHAR* Photograph[][3] = {
	{
		TEXT("I thought I was looking out the window. Turns out I was grinning at you the whole time."),
		TEXT("You can tell exactly when I forgot to be nervous. Here, just by my eyes."),
		TEXT("Keep that one. I want proof I got a turn in the good seat.")
	},
	{
		TEXT("There's a bit of my old walk to work in that corner. It's shorter than it feels."),
		TEXT("Funny. I'd never thought about what the roofs looked like. You got them just right."),
		TEXT("I used to stand down there and count how long a ship took to disappear.")
	},
	{
		TEXT("I tried following the road until I lost it. I can find it again in this one."),
		TEXT("I like that bit along the edge, where the light changes. It only lasted a second."),
		TEXT("I wish I'd known how quiet it gets up there. I would have gone years ago.")
	},
	{
		TEXT("That thin line. All the weather I've ever waited out fits under it."),
		TEXT("I keep turning this one over. It still feels like we're the ones standing still."),
		TEXT("You know what caught me out? How quickly the sky went black.")
	}
};
inline constexpr auto Picture = TEXT("Can we get a picture when we're up? Hold steady and I'll tell you when it's clear.");
inline constexpr auto Steady = TEXT("That's it. I've got a steady view.");
inline constexpr auto Print = TEXT("Got it. Let's look at it together when we get back.");
inline constexpr auto OnFile = TEXT("I put the picture with my number. Look it up whenever you like.");
inline constexpr auto Occupied = TEXT("Looks like somebody beat me to that seat. Maybe next time.");
inline constexpr auto Ramp = TEXT("Could you bring the ramp down first? I can meet you there.");
inline constexpr auto Duties = TEXT("I can't leave just yet. Try me when I'm out for a walk.");
inline constexpr auto Obstructed = TEXT("I can't get round to the back of your ship. Is there another pad?");
inline constexpr auto UnderWay = TEXT("I'm on my way. Which side's the window on?");
inline constexpr auto Waiting = TEXT("Over here! By the ramp. Is it all right if I come up?");
inline constexpr auto Ascend = TEXT("All right. I'll take the seat on the left.");
inline constexpr auto Reminder = TEXT("Shall I go ahead? You can give me a shout or go up first.");
inline constexpr auto Passing = TEXT("Let me squeeze past you a second.");
inline constexpr auto Cancel = TEXT("No trouble. I'll head back. Give me a shout another time.");
inline constexpr auto CancelDeck = TEXT("Just let me get my things. I'll be down in a minute.");
inline constexpr auto ReturnPad = TEXT("Can you take me back to my port? I'll get out when you lower the ramp.");
inline constexpr auto Fastened = TEXT("I'm strapped in. Take us up when you're ready.");
inline constexpr auto Still = TEXT("I'm all set. Take your time.");
inline constexpr const TCHAR* First[] = {
	TEXT("Oh! I can see the roof of my place from here."),
	TEXT("There goes the pad. I've watched this bit from below so many times."),
	TEXT("That little bump just as the ground lets go. I love that.")
};
inline constexpr const TCHAR* High[] = {
	TEXT("Look how the light moves over the ground. That's the shadow of a whole cloud."),
	TEXT("When I was little I used to think the clouds ought to hold us up."),
	TEXT("All those years walking the same streets. From up here I can cover them with my thumb.")
};
inline constexpr const TCHAR* Space[] = {
	TEXT("I know that bright one. I used to look for it through the laundry window."),
	TEXT("Can we coast for a minute? I want to hear how quiet it gets."),
	TEXT("There's the curve. I tried to draw it once. I never got the blue right.")
};
inline constexpr auto Stopover = TEXT("I'll stay with the ship. Drop me back where we started when you're ready.");
inline constexpr auto Thanks = TEXT("Look at that, we're home. Thanks for taking me. I've been wanting to do that for ages.");
inline constexpr auto Remember = TEXT("I keep looking up when I hear a drive go over. Is that you out there?");
inline constexpr auto Seated = TEXT("It's a good view from this side. Do you always fly alone?");
inline constexpr auto AskStart = TEXT("That moment before we lift. Everyone goes quiet at the same time.");
inline constexpr auto AskAir = TEXT("The bit where our shadow gets so small it slips away.");
inline constexpr auto AskStars = TEXT("That first star in the middle of the day. I didn't expect it to be so sharp.");
inline constexpr auto End = TEXT("I'm heading back now. See you around.");
inline constexpr auto Welcome = TEXT("Good to see you. Still offering me that flight?");
}
}
