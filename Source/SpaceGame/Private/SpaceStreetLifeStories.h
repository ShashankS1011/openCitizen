#pragma once

#include "SpaceLocalStories.h"

namespace SpaceStories
{
	inline constexpr FStory FolioArchive = {
		TEXT("I found a pencil drawing of this street in a book on tides. There was a little ferry where the crossing is now."),
		{
			{TEXT("Who drew it?"),
			 TEXT("A girl who missed the boat. She drew every face in the queue while they waited for the next one."),
			 TEXT("I found her name on the back of the drawing. She became a surveyor.")},
			{TEXT("Can you still see the old landing?"),
			 TEXT("The stone at the foot of our stairs came from it. That's why the edges are so smooth."),
			 TEXT("A reader brought me a photo of the old landing. You can pick out the stones like teeth.")}
		}
	};
	inline constexpr FStory TeaExchange = {
		TEXT("My grandmother could tell the hour by the sound of the kettles in this square."),
		{
			{TEXT("What did noon sound like?"),
			 TEXT("A screaming row. Every stall was making tea for the crews coming off shift."),
			 TEXT("I counted nine kettles at noon today. There used to be thirty.")},
			{TEXT("Any good hour for a quiet cup?"),
			 TEXT("Just before the lamps come on. That's when we pour the last of the day for each other."),
			 TEXT("I put another chair out by the lamps. Stay as long as you like.")}
		}
	};
	inline constexpr FStory CivicMail = {
		TEXT("A man once tried to post a jar of fireflies through this office. Paid for each one separately."),
		{
			{TEXT("How did you count them?"),
			 TEXT("Slowly. Then he told me the number was written on the lid."),
			 TEXT("Saw the firefly man again. He gave me a jar of honey. Just the one stamp this time.")},
			{TEXT("Where were they going?"),
			 TEXT("To the night garden at Highport. I carried the jar up there myself on my day off."),
			 TEXT("The garden sent a picture last week. The whole ceiling was lit up.")}
		}
	};
}
