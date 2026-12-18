#pragma once

#include "SpaceHandSpeech.h"
#include "SpaceLocalStories.h"
#include "SpaceTernStories.h"
#include "SpaceArcadeStories.h"
#include "SpaceSaffronStories.h"
#include "SpaceRainStories.h"
#include "SpaceStreetLifeStories.h"

namespace SpaceHandSpeech
{
	// Match the story already used for this person, even if they move
	// away from their post. Both answers make sense in either order.
	struct FPersonal
	{
		const SpaceStories::FStory* Story;
		FConfession Words;
	};

	inline constexpr FPersonal Personal[] = {
		{&SpaceStories::FolioArchive, {
			TEXT("Behind the returns desk. There was a gap at the back where the letters fell out of the books. I thought they were for me."),
			TEXT("I'd have put the dates on my drawings. My old street's been pulled down twice. Even I can't tell which one I drew.")}},
		{&SpaceStories::TeaExchange, {
			TEXT("A yellow stool in my grandmother's kitchen. When I was tall enough to reach the tap, she let me fill the pots."),
			TEXT("I sold my grandmother's tea tin when I was clearing out her rooms. I wish I'd kept it, just to lift the lid.")}},
		{&SpaceStories::CivicMail, {
			TEXT("The little door in a sorting counter, right at my height. A hand would come through with an orange on Fridays."),
			TEXT("I'd turn round at the ferry. It took me a month to get my brother's letter. I could have caught him that afternoon.")}},
		{&SpaceStories::RainClerk, {
			TEXT("Under the bridge, waiting for my mother. You could see her blue sandals through the slats."),
			TEXT("I'd have made my mother sit down. Three days handing out water, and I was big enough to take a turn.")}},
		{&SpaceStories::RainWeaver, {
			TEXT("The yard behind the dyer's. My sister and I used to get lost between the sheets. We'd whistle to find each other."),
			TEXT("My sister and I had a whistle each. I can do mine, but when I try to show my kids how she answered, I get stuck.")}},
		{&SpaceStories::RainPotter, {
			TEXT("A cool room with a clay floor. I used to take my shoes off and leave a row of little toes along the wall."),
			TEXT("I threw away my first cup. Bent right over to one side. I'd fill it with flowers now.")}},
		{&SpaceStories::RainServer, {
			TEXT("A roof just after sundown. My uncle had to carry me up the ladder. He'd point out the first light in every yard."),
			TEXT("I'd ask my uncle how to find the way back across the roofs. One summer he stopped going up, and now I can't remember.")}},
		{&SpaceStories::TernClerk, {
			TEXT("A mail boat, under a bench. Somebody had left a pair of boots there, and I went to sleep with my head between them."),
			TEXT("I told a woman her son's boat hadn't come in. It had, under a new name. She sat here all night.")}},
		{&SpaceStories::TernCook, {
			TEXT("The breakfast room at home. My dad would give me all the little circles he cut out of the centre of the rolls."),
			TEXT("I'd ask my dad what went into his breakfast rolls. He used the same cup for everything, and we never did find it.")}},
		{&SpaceStories::TernPhotographer, {
			TEXT("A room lit by one red bulb. My mother used to make funny faces through a square of orange glass."),
			TEXT("There's a box of pictures of my family on holiday. I'm behind the camera in every one. I'd hand it to somebody.")}},
		{&SpaceStories::TernLibrary, {
			TEXT("A narrow bunk, just big enough for two if one of you was a book. Mine was about a fox who stole a boat."),
			TEXT("I lent my favourite book to a boy on a crossing. I wrote my address inside it, then we moved. I'd like to know what he thought of the ending.")}},
		{&SpaceStories::ArcadeTempo, {
			TEXT("A shop with a hundred clocks. They went off in order, like little steps running across the wall."),
			TEXT("My daughter wanted a clock that went backwards. I explained for ages why it was a silly idea. Should've made it.")}},
		{&SpaceStories::ArcadeSelvedge, {
			TEXT("The floor under a cutting table. I could tell which customer had been in by the colour of the scraps."),
			TEXT("I made my brother a coat and took it back to fix the cuffs. He left before I finished. It's still on the hanger.")}},
		{&SpaceStories::ArcadeClement, {
			TEXT("Two steps down to a warm room. I used to stand on the top one and wait for a heel of bread."),
			TEXT("I'd put my old partner's name back on the window. We fell out over a bag of flour. Ridiculous, really.")}},
		{&SpaceStories::ArcadeOrchid, {
			TEXT("A little square of warm glass above my bed. In the morning I could see the roots of a plant pressed against it."),
			TEXT("I once carried an orchid halfway round the planet for a prize. I'd leave it in the ground and take my mum to see it.")}},
		{&SpaceStories::ArcadeLucent, {
			TEXT("A dark shed with a strip of daylight coming in under the door. I'd line up bits of coloured glass in it."),
			TEXT("I'd split the money from my first sale with my sister. She found the stone. All I did was polish it.")}},
		{&SpaceStories::ArcadeTrundle, {
			TEXT("A long slope behind the depot. Dad would sit me in the empty cart and walk me down, one wheel in the gutter."),
			TEXT("I'd let Dad have the first ride in my cart. He spent a whole summer on the steering and never once got to sit up front.")}},
		{&SpaceStories::ArcadePost, {
			TEXT("A red step outside the post office. We had to sit there until my aunt came out with her bicycle."),
			TEXT("I went through a whole sack of old cards and only kept the ones with good pictures. I miss seeing the handwriting.")}},
		{&SpaceStories::QuayBaker, {
			TEXT("My grandad's kitchen. He used to fold a little bird out of the last scrap of dough. I always took the wings first."),
			TEXT("I'd get up earlier. I helped my grandad in the shop for ten years. Never once saw him put those first loaves in.")}},
		{&SpaceStories::CoastLine, {
			TEXT("The end of a jetty, between two big yellow posts. I thought they were holding the sea back."),
			TEXT("I'd let my boy teach me to drive. He asked me once on an empty stretch of line. I was afraid of looking a fool.")}},
		{&SpaceStories::LampMarket, {
			TEXT("A tent made out of our washing. My dad had a torch with a red bulb. We could stay up as late as we liked in there."),
			TEXT("I'd go and see my sister light the canal for the first time. She said there were so many boats you could walk across.")}},
		{&SpaceStories::SaffronKitchen, {
			TEXT("A tiled step, cold even in summer. My mother would sit me there with a little bowl of peas to shell."),
			TEXT("I'd keep the first menu my mother and I wrote. She drew a picture for every dish so I could read it too.")}},
		{&SpaceStories::LostParcels, {
			TEXT("The inside of a travelling case. Dark blue lining, two silver buckles. I was a champion at hiding."),
			TEXT("A boy asked me to hold his place in a queue once. By the time he got back the boat was full. I'd give him mine.")}},
		{&SpaceStories::RedVinyl, {
			TEXT("A room above a dance hall. The floor bounced on Saturdays. You could almost jump without getting out of bed."),
			TEXT("I'd leave the machine on after the last song. The band used to sit there doing impressions of each other. That was the best bit.")}},
		{&SpaceStories::SeedLedger, {
			TEXT("The end of a long bed of mint. My sleeves smelt of it all the way home."),
			TEXT("I'd leave a row of the bitter little plums. My father grew them for the colour, and that seemed silly to me then.")}},
		{&SpaceStories::NightBloom, {
			TEXT("The ferry steps at night. My mother wore a coat with glass buttons. I could pick her out halfway across the water."),
			TEXT("I used to wrap my flowers in old charts. I'd keep the one with a little island called Sunday. I want to go there.")}},
		{&SpaceStories::GraftRoom, {
			TEXT("A patch of white paint partway up a tree. My uncle would lift me up to it every spring to see how much I'd grown."),
			TEXT("I'd give my uncle a cutting before he moved away. By the time he asked for one, the old tree was gone.")}},
		{&SpaceStories::GlassRoof, {
			TEXT("Inside a greenhouse on a wet afternoon. My dad put a tin cup under every leak. Quite a concert."),
			TEXT("I'd go up on the roof with my friends. They watched a whole eclipse while I stood inside looking for a good pair of glasses.")}},
		{&SpaceStories::Clinic, {
			TEXT("A waiting room with a blue fish on the wall. If you walked past very slowly, its eye followed you."),
			TEXT("I'd spend a little longer with the families. I knew everything that was going on behind the clinic doors. They didn't.")}},
		{&SpaceStories::Pilot, {
			TEXT("My mother's lap by a round window. We flew through cloud for ages. I thought the whole world had gone white."),
			TEXT("I'd put a name to every face in my first crew picture. I've got two left that I just can't place.")}},
		{&SpaceStories::Grower, {
			TEXT("A warm strip of dirt by the back wall. I was allowed to grow whatever I wanted. I planted a spoon."),
			TEXT("I'd let the field go to flowers for one summer. When I was little we could hear the bees from the house.")}},
		{&SpaceStories::Galleria, {
			TEXT("The back of a freight lift. My aunt would let me press all the buttons on the way home from work."),
			TEXT("I sold my share in a little bar on the coast. I still think about the way the sun came in through the green glass.")}},
		{&SpaceStories::Sundial, {
			TEXT("A lamp at the end of the corridor. It was on a timer and I thought somebody lived in there, turning it on for me."),
			TEXT("I'd have stayed awake for my first sunrise up here. My dad carried me all the way to the glass and I slept through it.")}},
		{&SpaceStories::Assay, {
			TEXT("A beach covered in little black pebbles. The whole lot would roll over together when a wave went out."),
			TEXT("I put a piece of my first find in a box with a label. A friend asked for the other half. I'd go back and say yes.")}},
		{&SpaceStories::Noodles, {
			TEXT("My sister's bunk above the kitchen. We could smell the broth in the morning before anyone turned the lights on."),
			TEXT("I'd sit down and eat with my sister. I kept saying I'd come round after the rush, and then her shift changed.")}}
	};
}
