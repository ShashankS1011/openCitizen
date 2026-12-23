#pragma once

#include <cstdint>

// What two hands aboard have to say to one another on a quiet watch. Four lines, turn about; whoever has
// walked over begins. Trades are FSpaceCrew::ERole in order, -1 for anybody.
namespace SpaceCrewLines
{
	enum class ENeed : std::uint8_t { Any, Empty, Laden, LowFuel, Damaged, Sour };
	enum { Anyone = -1, Gunner, Engineer, Navigator, Quartermaster, Security, Pilot };

	struct FTalk
	{
		int Comes, Stays;
		ENeed Need;
		const TCHAR* Lines[4];
	};

	inline constexpr FTalk Talks[] = {
		{Engineer, Navigator, ENeed::Any, {
			TEXT("How long to the marker?"), TEXT("Long enough. Why?"),
			TEXT("A cooler wants flushing. I need her quiet for it."), TEXT("Take ten minutes. I'll hold her straight.")}},
		{Quartermaster, Engineer, ENeed::Any, {
			TEXT("That rattle by the forward rack. Is that you or me?"), TEXT("You. There's a strap loose on the end case."),
			TEXT("I tightened that one this morning."), TEXT("Then tighten the one next to it.")}},
		{Engineer, Quartermaster, ENeed::Any, {
			TEXT("You've got my torque key."), TEXT("I've got a torque key."),
			TEXT("Has it got blue tape on the handle?"), TEXT("It did when I borrowed it.")}},
		{Gunner, Engineer, ENeed::Any, {
			TEXT("The left mount's slow to come round."), TEXT("Slow, or are you early?"),
			TEXT("Half a second. I counted."), TEXT("I'll grease the ring. Count again after.")}},
		{Navigator, Quartermaster, ENeed::Any, {
			TEXT("What did we end up paying for the coffee?"), TEXT("You don't want to know."),
			TEXT("That bad?"), TEXT("Drink it slowly.")}},
		{Quartermaster, Navigator, ENeed::Any, {
			TEXT("Anything on the board for tonight?"), TEXT("Dust off the port side. Nothing in it."),
			TEXT("You said that last time."), TEXT("Last time I said it was probably nothing.")}},
		{Gunner, Navigator, ENeed::Any, {
			TEXT("If somebody comes up behind us, which way do you turn?"), TEXT("Toward them."),
			TEXT("Everyone says away."), TEXT("Everyone gets shot in the engine.")}},
		{Security, Anyone, ENeed::Any, {
			TEXT("Did you leave the ramp unlocked on that last pad?"), TEXT("For a minute. I had my arms full."),
			TEXT("A minute's plenty."), TEXT("All right. I'll call you next time.")}},
		{Anyone, Anyone, ENeed::Any, {
			TEXT("Did you sleep?"), TEXT("Some. The pump by my bunk ticks."),
			TEXT("It's supposed to tick."), TEXT("Then it's in very good health.")}},
		{Anyone, Anyone, ENeed::Any, {
			TEXT("When were you last home?"), TEXT("Two winters back. My sister had painted the whole house."),
			TEXT("Good colour?"), TEXT("Yellow. All of it.")}},
		{Anyone, Anyone, ENeed::Any, {
			TEXT("Can you smell that?"), TEXT("Warm dust. The heater's come on."),
			TEXT("First time since the mountains."), TEXT("Give it an hour. It passes.")}},
		{Quartermaster, Anyone, ENeed::Empty, {
			TEXT("The hold's empty. Hear that echo?"), TEXT("I like it. You can walk in a straight line."),
			TEXT("Nobody pays us for walking in a straight line."), TEXT("The captain'll find us something.")}},
		{Quartermaster, Anyone, ENeed::Laden, {
			TEXT("Mind yourself back there. We're full to the doors."), TEXT("Anything that bites?"),
			TEXT("Only the paperwork."), TEXT("Then I'll go round it.")}},
		{Navigator, Engineer, ENeed::LowFuel, {
			TEXT("We're light on fuel."), TEXT("How light?"),
			TEXT("One good jump. Not two."), TEXT("Then somebody should tell the captain about the one.")}},
		{Anyone, Engineer, ENeed::Damaged, {
			TEXT("How bad is she?"), TEXT("She'll fly. I wouldn't slam any doors."),
			TEXT("And if somebody does?"), TEXT("Then we'll both know about it.")}},
		{Anyone, Anyone, ENeed::Sour, {
			TEXT("You said you'd talk to the captain about the pay."), TEXT("I said I'd think about it."),
			TEXT("And?"), TEXT("Next port. If it's still like this.")}},
	};
	inline constexpr int Count = int(sizeof(Talks)/sizeof(Talks[0]));
	static_assert(Count <= 32);
}
