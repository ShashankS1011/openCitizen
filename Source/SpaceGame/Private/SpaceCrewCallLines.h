#pragma once

#include "SpaceCrewCalls.h"

// The words for what the crew call out in a fight (SpaceCrewCalls.h). Short: they are holding on to something.
// {clock} three o'clock high, {range} two kilometres, {count} three, {face} port, {left} left.
namespace SpaceCrewCallLines
{
	struct FWords { const TCHAR* Lines[4]; };

	inline constexpr FWords Words[] = {
		{{TEXT("")}},
		{{TEXT("Contact, {clock}, {range}."), TEXT("Somebody at {clock}. {range} and coming."), TEXT("I've got one. {clock}."), TEXT("Contact. {clock}, {range} out.")}},
		{{TEXT("{Count} of them, {clock}, {range}."), TEXT("{Count} contacts. {clock}."), TEXT("Here they come. {Count}, {clock}."), TEXT("{Count} more on the scope, {clock}.")}},
		{{TEXT("One behind us. Break!"), TEXT("On our tail!"), TEXT("Behind us, {range}. Turn!"), TEXT("Shake it off, it's right behind us.")}},
		{{TEXT("It's flipped. Nose on us!"), TEXT("Watch it, that one's facing back!"), TEXT("Flying backwards, guns on us!"), TEXT("Guns on us, it's turned round!")}},
		{{TEXT("{move}"), TEXT("{move}"), TEXT("{move}"), TEXT("{move}")}},
		{{TEXT("{Count} hanging back. They're taking turns."), TEXT("{Count} up high, waiting for a gap."), TEXT("Don't forget the {count} sitting out."), TEXT("{Count} holding off. Watch for them.")}},
		{{TEXT("{Face} shield's gone. Keep them off it."), TEXT("We've lost the {face} shield!"), TEXT("Nothing left on the {face} side."), TEXT("{Face} shield's down. Turn her!")}},
		{{TEXT("{Face} shield's back."), TEXT("Got you some {face} shield again."), TEXT("{Face} side's holding."), TEXT("{Face} shield's coming up.")}},
		{{TEXT("That's into the hull now, captain."), TEXT("She's taking it in the frames."), TEXT("We're losing plate back here."), TEXT("Hull's hurt. She'll still turn.")}},
		{{TEXT("She won't take much more of this!"), TEXT("Captain, we have to get out of here."), TEXT("One more like that and we're walking home."), TEXT("She's coming apart!")}},
		{{TEXT("Good hits."), TEXT("That hurt."), TEXT("You're on it. Stay there."), TEXT("Hits. Keep going.")}},
		{{TEXT("That one's nearly done."), TEXT("Trailing smoke. Finish it."), TEXT("One more burst."), TEXT("It's falling to bits.")}},
		{{TEXT("Got it. {Count} left."), TEXT("That's one. {Count} to go."), TEXT("Gone. {Count} more."), TEXT("Scratch that one. {Count} still out there.")}},
		{{TEXT("One left."), TEXT("Just the one now."), TEXT("Last one, captain."), TEXT("One more and we can breathe.")}},
		{{TEXT("That's all of them. Nice flying."), TEXT("Scope's clear."), TEXT("Clear. Is everyone in one piece?"), TEXT("Nothing left out there. I'll check the damage.")}},
	};
	static_assert(sizeof(Words)/sizeof(Words[0]) == static_cast<int>(SpaceCrewCalls::ECall::Count));

	inline constexpr const TCHAR* Moves[] = {TEXT(""), TEXT("Breaking hard. Stay with it."), TEXT("Rolling. Wait for it."), TEXT("Gone under us. Look down."),
		TEXT("Going up, over the top!"), TEXT("It wants you to overshoot. Ease off."), TEXT(""), TEXT("That one's running for it.")};
	inline constexpr const TCHAR* Numbers[] = {TEXT("none"), TEXT("one"), TEXT("two"), TEXT("three"), TEXT("four"), TEXT("five"), TEXT("six"), TEXT("seven"), TEXT("eight"), TEXT("nine"),
		TEXT("ten"), TEXT("eleven"), TEXT("twelve")};
	inline constexpr const TCHAR* Faces[] = {TEXT("forward"), TEXT("aft"), TEXT("port"), TEXT("starboard")};
}
