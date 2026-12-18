#pragma once

#include "CoreMinimal.h"

class ASpaceNpc;

namespace SpaceStories
{
	struct FExchange
	{
		const TCHAR* Question;
		const TCHAR* Reply;
		const TCHAR* Reunion;
	};

	struct FStory
	{
		const TCHAR* Opening;
		FExchange Follow[2];
	};

	const FStory& ForResident(const ASpaceNpc& Speaker);

	// The two continuations each have a later callback. Keep these independent
	// of map state as a contact can change shifts and move between buildings.
	inline constexpr FStory Workshop = {
		TEXT("My first berth was on a courier. You learn every sound a ship makes. The day one of them stops, that's when you worry."),
		{
			{TEXT("Which sound did you lose?"),
			 TEXT("A little tick under my bunk. I'd been trying to sleep through it for six months. I woke up the second it stopped."),
			 TEXT("You know that tick I told you about? Heard it on a tug this morning. Took me right back.")},
			{TEXT("What was the courier called?"),
			 TEXT("Small Mercy. Ten letters if you count the two the yard painted over by mistake."),
			 TEXT("I dug out a picture of the Small Mercy. I'd forgotten she used to be yellow.")}
		}
	};
	inline constexpr FStory Dispatch = {
		TEXT("I used to fly the night run. Now I know every hull on the board, and I sleep in the same bed twice in a row."),
		{
			{TEXT("Do you miss the night run?"),
			 TEXT("The first ten minutes. The city lights slide under your feet, and for once nobody needs anything."),
			 TEXT("Got ten minutes of peace before the rush today. Almost as good as flying.")},
			{TEXT("What made you come ashore?"),
			 TEXT("My kid drew a picture of the family. I was a little dot up in the corner. That did it."),
			 TEXT("I've got a new drawing for the office wall. This time I'm holding the dog.")}
		}
	};
	inline constexpr FStory Watch = {
		TEXT("People tell you all sorts of things when you're the only one awake at the end of a shift. Mostly who they miss."),
		{
			{TEXT("Who do you miss?"),
			 TEXT("My sister. She used to call at four in the morning to read me the bad bits of whatever she was writing."),
			 TEXT("My sister called. She's writing a mystery now. I already know who did it.")},
			{TEXT("Who listens when your shift ends?"),
			 TEXT("The baker. First batch is out when I knock off. Half a loaf and a chance to complain."),
			 TEXT("You caught me just thinking about that bread again.")}
		}
	};
	inline constexpr FStory Bar = {
		TEXT("I keep the corner table free until the last shuttle comes in. Someone always turns up with their whole life in one bag."),
		{
			{TEXT("Was that your table once?"),
			 TEXT("For six nights. On the seventh the owner handed me an apron and told me to make myself useful."),
			 TEXT("Saved you the corner for a minute. Old habits.")},
			{TEXT("What's in the bag?"),
			 TEXT("Once, a very cross little cat. Got loose in the kitchen. We were still finding paw prints a week later."),
			 TEXT("No cats on the shuttle today. The kitchen's relieved.")}
		}
	};
	inline constexpr FStory Market = {
		TEXT("My mother bought half a freighter of citrus on a hunch. Sold every crate before the ramp touched down. I've been trying to beat that deal for years."),
		{
			{TEXT("How did she know?"),
			 TEXT("A cook asked for three lemons. She asked how many kitchens he'd tried. He said all of them."),
			 TEXT("Got a cook asking for limes today. I'm going to let someone else take that bet.")},
			{TEXT("What's the closest you've come?"),
			 TEXT("Six hundred pairs of socks. The laundry on a passenger liner packed up. I had three hours to find a supplier."),
			 TEXT("Hey, it's my lucky pilot. Guess who's just put in another order for socks.")}
		}
	};
	inline constexpr FStory Clinic = {
		TEXT("You can tell a lot about a port by who sits in the waiting room after a long flight. People here stay until their friends come out."),
		{
			{TEXT("Even on the long nights?"),
			 TEXT("We keep a deck of cards in the drawer. By dawn even the quiet ones are teaching each other games."),
			 TEXT("Someone finally brought us a deck with all four aces.")},
			{TEXT("What if you travel alone?"),
			 TEXT("Then one of us sits with you. I keep a spare chair by the door for just that."),
			 TEXT("That chair by the door got a lot of use last night.")}
		}
	};
	inline constexpr FStory Court = {
		TEXT("Listen when the wind stops. You can hear people talking clear across the court. That's when I take my break."),
		{
			{TEXT("Anything worth overhearing?"),
			 TEXT("Two kids practising their wedding vows. They must have been about seven. Very serious business."),
			 TEXT("Those kids have moved on to racing each other around the court. Probably for the best.")},
			{TEXT("How do you know when it'll stop?"),
			 TEXT("Watch the cloth above the stalls. The high corners go slack a few seconds before you feel it down here."),
			 TEXT("Been watching the awnings like I showed you?")}
		}
	};
	inline constexpr FStory Harbour = {
		TEXT("When I first got here I kept taking the long way home, down past the water. Still do, actually."),
		{
			{TEXT("What am I missing down there?"),
			 TEXT("There's a moment when the lamps come on but the sky's still blue. You get two cities for the price of one."),
			 TEXT("Did you see the lights on the water yet?")},
			{TEXT("Ever take the short way?"),
			 TEXT("Once. Saved nine minutes and walked straight into my supervisor. Took me an hour to get away."),
			 TEXT("Took the scenic route again. No sign of my supervisor.")}
		}
	};
	inline constexpr FStory Station = {
		TEXT("I still stop at the glass to watch the planet roll by. Some people say it wears off. Hasn't yet."),
		{
			{TEXT("What do you look for?"),
			 TEXT("The edge of night. From down there it takes a whole evening. Up here you can see the shape of it."),
			 TEXT("You just missed a beautiful sunrise. There'll be another.")},
			{TEXT("Ever wish you were down there?"),
			 TEXT("Every time I remember what rain smells like. Then I remember wet socks."),
			 TEXT("There you are. Any news from solid ground?")}
		}
	};
	inline constexpr FStory Lodger = {
		TEXT("I came through on a short contract. Then one of the regulars started saving a seat for me. Been here ever since."),
		{
			{TEXT("How short was the contract?"),
			 TEXT("Ten days. I still have the return ticket somewhere. Must be worth something to a collector by now."),
			 TEXT("Found that old ticket in a coat pocket. Still legible, just.")},
			{TEXT("Do you still sit together?"),
			 TEXT("On our days off. Sometimes we just sit there and watch people come and go."),
			 TEXT("I was telling my friend about you. We could always pull up another chair.")}
		}
	};
	inline constexpr FStory Pilot = {
		TEXT("I keep saying I'll take a month off. Then somebody mentions a route I've never flown."),
		{
			{TEXT("What do you pack for a new route?"),
			 TEXT("A pencil. When the nav computer disagrees with the port chart, I like to keep a record of who was right."),
			 TEXT("You'd laugh. Found five pencils in my flight suit.")},
			{TEXT("Where would you go on leave?"),
			 TEXT("A place where I could hear the ocean from my bed. And no early departures."),
			 TEXT("I got a day off. Slept straight through it.")}
		}
	};
	inline constexpr FStory Grower = {
		TEXT("We're on our fourth harvest from the same little envelope of seeds. I keep the envelope in my locker."),
		{
			{TEXT("Who sent the seeds?"),
			 TEXT("A friend I went to school with. We used to get in trouble for digging up the courtyard."),
			 TEXT("Sent a packet of seeds back to my old school. Let's see what they make of it.")},
			{TEXT("What have you grown?"),
			 TEXT("Tiny yellow tomatoes. You can eat a dozen before you've walked the length of the row."),
			 TEXT("The tomatoes are coming in again. You can smell them from the doorway.")}
		}
	};
	inline constexpr FStory Galleria = {
		TEXT("See that gap between the bottles? I leave it for the glass a pilot brought up from the old docks. Somebody's borrowed it again."),
		{
			{TEXT("What's special about it?"),
			 TEXT("It's got the waterline etched round the rim. Fill it up and the little boats look like they're floating."),
			 TEXT("There's my glass back. Look close. You can see the strings of lights between the boats.")},
			{TEXT("Any suspects?"),
			 TEXT("Try somebody with a window seat and a weakness for souvenirs. Half the room, on a good night."),
			 TEXT("It was the morning crew. They'd planted a cutting in it. Little green leaves and all.")}
		}
	};
	inline constexpr FStory Sundial = {
		TEXT("Every time the sun gets past the edge of the planet it lights up exactly one stool in here. See the worn one?"),
		{
			{TEXT("Who gets to sit there?"),
			 TEXT("First one in. I've had regulars take the long way round on the shuttle just to get the timing right."),
			 TEXT("You're early. Plenty of time to claim the good seat.")},
			{TEXT("Is that how you tell the time?"),
			 TEXT("Better than my watch. I keep it on home time so I know when I can ring my dad."),
			 TEXT("Got my dad on the line last night. He wanted to know how the bar was doing.")}
		}
	};
	inline constexpr FStory Assay = {
		TEXT("A courier brought me a stone that rang like a bell. I could hear her coming all the way down the corridor."),
		{
			{TEXT("What was it worth?"),
			 TEXT("A few credits by weight. She took it home as a present for her son. I'd have done the same."),
			 TEXT("The kid put that stone on a string by the door. They've got a doorbell now.")},
			{TEXT("Have you heard another one since?"),
			 TEXT("I've tried every sample in this room. Closest I got was the lid off my lunch tin."),
			 TEXT("I think I found a second one. The next shift's getting sick of me testing it.")}
		}
	};
	inline constexpr FStory Noodles = {
		TEXT("I used to write the orders down. Then I realised everybody coming off that shuttle wants the same thing."),
		{
			{TEXT("What's everyone having?"),
			 TEXT("Wide noodles. Double broth. Something to warm your hands on while you wait for your bag."),
			 TEXT("I finally found a bowl big enough for all that broth.")},
			{TEXT("Even the shuttle crew?"),
			 TEXT("They sneak round here before the first run and eat the crunchy bits out of the bottom of the pot."),
			 TEXT("Saved some of the good bits for myself this morning. For once.")}
		}
	};
}
