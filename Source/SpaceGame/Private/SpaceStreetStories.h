#pragma once

// The index is part of a save. Append new subjects at the end. A passing
// player can join either participant. The reply depends on whose side
// they picked AND which person they spoke to.
namespace SpaceStreet
{
	enum class EPlace { Commons, Valley, Harbour, Market, Orbit };

	struct FVote
	{
		const TCHAR* Choice;
		const TCHAR* Replies[2];
		const TCHAR* Later;
	};

	struct FTopic
	{
		EPlace Place;
		const TCHAR* Lines[4];
		const TCHAR* Question;
		const TCHAR* Invitation;
		FVote Votes[2];
	};

	inline constexpr FTopic Stories[] = {
		{EPlace::Valley, {
			TEXT("Found another little boot in the south field."),
			TEXT("Same as the one on your fence?"),
			TEXT("Same yellow buckle. Other foot."),
			TEXT("That's a pair. Put them both on the fence.")
		}, TEXT("Who lost those boots?"),
		TEXT("No one's claimed them since harvest. Do we give them to the school or leave them up?"), {
			{TEXT("Give them to the school."), {
				TEXT("Exactly. Kids turn up there in slippers when it rains."),
				TEXT("All right. I'll tell the teacher where we found them.")},
				TEXT("Those yellow boots went to a little boy. He wore them all the way home in the sun.")},
			{TEXT("Leave the pair on the fence."), {
				TEXT("Another week, then. After that I'm taking them in."),
				TEXT("Someone's bound to come past and spot that yellow.")},
				TEXT("You were right about the fence. Found a jar of honey there in place of the boots.")}
		}},
		{EPlace::Valley, {
			TEXT("Hear the freight lift last night? I reckon that's a bearing."),
			TEXT("It's the frogs in the ditch."),
			TEXT("You're telling me the frogs quit when the lift stops?"),
			TEXT("I'm telling you they sing along.")
		}, TEXT("What's that noise at night?"),
		TEXT("You've got the deciding vote. Frogs or a bearing?"), {
			{TEXT("My money's on the lift."), {
				TEXT("Thank you. I can tell a bearing when I hear one."),
				TEXT("Two pilots in a room and the answer's always going to be mechanical.")},
				TEXT("They oiled the lift. Slept straight through the night for the first time in a week.")},
			{TEXT("I want to hear those frogs."), {
				TEXT("I'll take a torch down there tonight. Settle it once and for all."),
				TEXT("Best seat in the house is on the bank by the footbridge.")},
				TEXT("We counted nineteen frogs at the ditch. Still some debate about which one's the singer.")}
		}},
		{EPlace::Harbour, {
			TEXT("The ferry's got a new bell. I want the old one back."),
			TEXT("That cracked thing made the windows shake."),
			TEXT("My dad could hear it from the top of the hill."),
			TEXT("So could everyone trying to sleep up there.")
		}, TEXT("What happened to the ferry bell?"),
		TEXT("They're taking suggestions. Restore the old bell or stick with the chime?"), {
			{TEXT("Bring the bell back."), {
				TEXT("There. A proper harbour ought to sound like one."),
				TEXT("Fine, but I'm drawing the line at sunrise.")},
				TEXT("The old bell's going on the pier. They're letting the night crew ring it once a year.")},
			{TEXT("Keep the chime."), {
				TEXT("You'd get on with the people upstairs."),
				TEXT("One more for a quiet morning. I'll add it to the list.")},
				TEXT("That new chime has a second note now. You can tell which ferry's coming in.")}
		}},
		{EPlace::Harbour, {
			TEXT("I've got one window table left on the launch."),
			TEXT("Save it for someone who's never seen the city from the water."),
			TEXT("I've been promising it to my gran for weeks."),
			TEXT("Then why didn't you put her name down?")
		}, TEXT("Who's getting the window seat?"),
		TEXT("A first timer or the woman who worked the quay for forty years?"), {
			{TEXT("Your gran earned that view."), {
				TEXT("She'd hate to hear it put that way. I'll book it under my name."),
				TEXT("Can't argue with forty years. We'll give her the good linen too.")},
				TEXT("Gran spent the whole trip pointing out where all the old boat sheds stood.")},
			{TEXT("Give a visitor their first look."), {
				TEXT("Gran can ride up front with me instead. She'd love that."),
				TEXT("Exactly. I still remember my first time coming round that bend.")},
				TEXT("The visitor at the window turned out to be a painter. Left us a sketch on the menu.")}
		}},
		{EPlace::Market, {
			TEXT("If you weave one more blue stripe, you'll be out of thread."),
			TEXT("That's why the last stripe goes in red."),
			TEXT("The buyer asked for indigo all the way across."),
			TEXT("The buyer's never seen how it looks in the shade.")
		}, TEXT("What are you weaving?"),
		TEXT("A canopy for a wedding. We've got just enough for a plain blue edge. Or we try the red."), {
			{TEXT("Keep the edge blue."), {
				TEXT("A promise is a promise. I'll unravel the sample for the last bit."),
				TEXT("Blue it is. I'll work a pattern into the knots instead.")},
				TEXT("The bride loved the blue canopy. She wants a smaller one for the courtyard.")},
			{TEXT("Show them the red in the shade."), {
				TEXT("Good point. I'll take both samples round this afternoon."),
				TEXT("I knew someone would see it my way. Like a little line of sunset.")},
				TEXT("They went with the red border. We got to keep a piece of the wedding cake.")}
		}},
		{EPlace::Market, {
			TEXT("That's too much cardamom for one pot."),
			TEXT("It's for the porters. They've been on the steps since dawn."),
			TEXT("They need water. Cold water."),
			TEXT("My father carried stone all his life. Always asked for hot tea.")
		}, TEXT("What's good after a day on the steps?"),
		TEXT("We're sending a jug up to the porters. Cold water or hot tea?"), {
			{TEXT("Water first."), {
				TEXT("I'll get it from the deep cistern. Stays cool till dusk."),
				TEXT("The water can go up now. Tea'll keep.")},
				TEXT("You saved us a trip. The porters brought the empty jug down on their way home.")},
			{TEXT("They could use a tea break."), {
				TEXT("I'll pack the cups. Nobody ever remembers the cups."),
				TEXT("A little cinnamon too, then. They'll smell it coming up the stairs.")},
				TEXT("The porters sent back dates with the teapot. I think that's an invitation to brew another.")}
		}},
		{EPlace::Orbit, {
			TEXT("You can have my bunk by the vent if I can have your window."),
			TEXT("You said the sunrise kept you up."),
			TEXT("It did. Now I miss it."),
			TEXT("Well, I've got quite attached to it myself.")
		}, TEXT("Is a window bunk worth the trouble?"),
		TEXT("The vent's quiet and the window gets the whole planet. Which would you take?"), {
			{TEXT("Give me the view."), {
				TEXT("See? I'll even take the early shift if it gets me that bunk."),
				TEXT("Now you see why I'm keeping it.")},
				TEXT("We rigged a mirror over the top bunk. Two views of the planet for the price of one.")},
			{TEXT("Nothing beats a quiet bunk."), {
				TEXT("Maybe I should just come up here for breakfast."),
				TEXT("That's what I've been saying. Keep the good night's sleep.")},
				TEXT("They cleaned the vent by our bunks. You can actually hear the clock now.")}
		}},
		{EPlace::Orbit, {
			TEXT("Whoever gets the last orange has to plant the seeds."),
			TEXT("In what? The garden's full."),
			TEXT("There's room under the lamp in the laundry."),
			TEXT("Everything in there smells like soap.")
		}, TEXT("Are you growing fruit up here?"),
		TEXT("We've got one orange left. Should we try the laundry or wait for a garden plot?"), {
			{TEXT("Give the laundry a chance."), {
				TEXT("I'll get a pot. Something heavy enough to stay put."),
				TEXT("I suppose a few leaves would look nice in there.")},
				TEXT("One of the orange seeds sprouted. Someone made it a little sign out of a laundry tag.")},
			{TEXT("Wait for a garden plot."), {
				TEXT("I'll put our names down before I forget."),
				TEXT("Thank you. You can have half the orange.")},
				TEXT("We got a spot in the garden. The orange is going in between two rows of onions.")}
		}},
		{EPlace::Commons, {
			TEXT("I've still got the first credit anybody paid me."),
			TEXT("You spent that on a pair of gloves."),
			TEXT("I've still got the gloves."),
			TEXT("You've replaced every finger twice.")
		}, TEXT("Are they still the same gloves?"),
		TEXT("Settle this for us. New fingers, new lining, same old cuffs. Same gloves?"), {
			{TEXT("Same cuffs, same gloves."), {
				TEXT("Exactly. I can still see my initials on the left one."),
				TEXT("So all I need for a new ship is my old seat?")},
				TEXT("Those old gloves are in for repairs again. They've been warned to leave the cuffs alone.")},
			{TEXT("You've made a new pair."), {
				TEXT("I suppose that makes me a very slow tailor."),
				TEXT("Finally. Someone who knows how repairs work.")},
				TEXT("We found enough old fingers in the sewing tin to make a third glove.")}
		}},
		{EPlace::Commons, {
			TEXT("I found a name for the new tug. Sunday Morning."),
			TEXT("Try calling that out three times in a hurry."),
			TEXT("What would you call her?"),
			TEXT("Dot. One breath and you're done.")
		}, TEXT("Can I put in a vote on that tug?"),
		TEXT("By all means. Sunday Morning or Dot?"), {
			{TEXT("Sunday Morning has character."), {
				TEXT("I'll get the long stencil out."),
				TEXT("We'll have to paint half of it round the corner.")},
				TEXT("You should see Sunday Morning in gold leaf. Cost more than the tow cable.")},
			{TEXT("Dot. Easy to remember."), {
				TEXT("I'll save the longer name for a bigger boat."),
				TEXT("One round window under the name and she'll be perfect.")},
				TEXT("The tug's out on her first job. You can just make out that little Dot on the scope.")}
		}}
	};
	inline constexpr int TopicCount = sizeof(Stories) / sizeof(Stories[0]);
}

