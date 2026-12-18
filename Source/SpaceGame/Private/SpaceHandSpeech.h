#pragma once

#include "CoreMinimal.h"

// Only spoken lines live here. The player's replies stay in the menu.
namespace SpaceHandSpeech
{
	inline constexpr const TCHAR* Invite[] = {
		TEXT("All right. Rock, paper, scissors. First to two gets to ask a question. An honest answer, mind."),
		TEXT("I've got a minute. Two points wins. Winner gets to ask anything."),
		TEXT("My hands are cold. This might help. First to two gets a question.")
	};
	inline constexpr const TCHAR* Again[] = {
		TEXT("Another game? I thought you'd never ask."),
		TEXT("This time I'm watching your thumb.")
	};
	inline constexpr const TCHAR* Beat = TEXT("One, two, go!");
	inline constexpr const TCHAR* Tied[] = {
		TEXT("Same again. You watching my hands?"),
		TEXT("Great minds. Let's try that again."),
		TEXT("You too? No point for that one.")
	};
	inline constexpr const TCHAR* Lost[] = {
		TEXT("You got me. One to you."),
		TEXT("All right, that's your point."),
		TEXT("I walked right into that one.")
	};
	inline constexpr const TCHAR* Won[] = {
		TEXT("That's mine. Keep up."),
		TEXT("One to me. You nearly had it."),
		TEXT("I saw that coming. My point.")
	};
	inline constexpr const TCHAR* Asked[] = {
		TEXT("You win. Go on, then. What do you want to know?"),
		TEXT("Fair enough, you beat me. One question. Make it a good one.")
	};
	inline constexpr const TCHAR* AskYou = TEXT("I get the question. What keeps you flying, even on the bad days?");
	inline constexpr const TCHAR* Draw = TEXT("Six rounds and we're even. I'll give you the question if we call it a draw.");
	inline constexpr const TCHAR* Left = TEXT("All right. We can leave it there.");
	inline constexpr const TCHAR* NeverMind = TEXT("No need to tell me. Some things you keep to yourself.");

	struct FConfession
	{
		const TCHAR* First;
		const TCHAR* Again;
	};
	// Earliest place and second chance. Several of these go back to
	// details from the speaker's ordinary life story.
	inline constexpr FConfession Dispatch = {
		TEXT("The end of a runway. My mother would sit me on her shoulders and I'd count the little wheels before they folded up."),
		TEXT("I'd come home a week early. My kid saved me a seat at the school play. It stayed empty all three nights.")
	};
	inline constexpr FConfession Workshop = {
		TEXT("Under my dad's workbench. He kept a biscuit tin full of washers down there. I'd sort them by the sound they made."),
		TEXT("I'd have kept a recording of my first ship, the Small Mercy. Even just the cabin fan. You forget the sound of home first.")
	};
	inline constexpr FConfession Neighbours = {
		TEXT("A kitchen with a red door. The twins next door used to push little drawings under it, just for me."),
		TEXT("I told my sister nobody gets paid for making things up. She sent me a copy of her first book. I owe her an apology.")
	};
	inline constexpr FConfession Market = {
		TEXT("A table at market. I could see everyone's boots under the cloth. I knew which pairs would stop and which would walk on."),
		TEXT("I sold a woman a compass once. I knew she was lost. Should have shut up shop for an hour and walked with her.")
	};
	inline constexpr FConfession Research = {
		TEXT("The ceiling of the public library. Little lights for every star you could see from the old town. They turned with the seasons."),
		TEXT("I helped clear out a shelf of old maps. There were notes in the margins, all the little places where people met. We saved the wrong side of the paper.")
	};
	inline constexpr FConfession Service = {
		TEXT("A bakery in the rain. The shutters were down, but I could see the orange light under the door. My aunt was in there."),
		TEXT("Our last night in the old place. I spent the whole evening washing glasses. Should've let them pile up and had a dance.")
	};
	inline constexpr FConfession Station = {
		TEXT("The window in the laundry bay. I'd watch the lights of the tugs come round while the blankets went round behind me."),
		TEXT("My first day down on a real beach, I kept checking my air. I'd go back and take my boots off this time.")
	};
	inline constexpr FConfession Desert = {
		TEXT("The shady side of a water tank. My brother and I would stand there and shout. You could hear us all the way across the yard."),
		TEXT("I'd climb up and help my neighbour with her roof. I was in such a hurry to move away. That roof's still missing a corner.")
	};
	inline constexpr FConfession Local[] = {
		{TEXT("A stairwell with a round window. I remember thinking the moon came in through it and went to sleep on the floor."),
		 TEXT("I used to get a call at the same time every week. I let the last one ring out. I'd pick up.")},
		{TEXT("The back seat of a little yellow bus. The driver knew where we lived. She'd wait for me to wake up."),
		 TEXT("I had a job offer on a ship once. I said no before I even looked at the route. Still wonder where I'd be.")},
		{TEXT("A garden above the tram line. Every time a car went under us, the tomatoes would shake."),
		 TEXT("I'd take the long way back with my friends more often. You never know when it's the last time everyone's walking home together.")}
	};
	inline constexpr const TCHAR* Answer[] = {
		TEXT("Home. Yeah. Funny how getting further away can feel like the right direction sometimes."),
		TEXT("The people. That's a good answer. Does anyone up there know you feel that way?"),
		TEXT("Somewhere you haven't been yet. I get that. Even a street I've never walked will do it for me.")
	};
	inline constexpr const TCHAR* Recall[] = {
		TEXT("I've been thinking about the first place I remember. I can see it a little clearer since we played."),
		TEXT("That question about second chances stayed with me. I'm glad you asked."),
		TEXT("How's the journey home going? You told me that's what keeps you flying."),
		TEXT("You ever tell your crew what you told me? About who you fly for?"),
		TEXT("Seen anywhere new since we played? I remember that's what gets you up there.")
	};
}
