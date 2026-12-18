#pragma once

// Spoken in passing. A guide can break off to attend to other business,
// so none of these lines promise a service the other resident may lack.
namespace SpaceWalk
{
inline constexpr const TCHAR* ComeAlong[] = {
	TEXT("Sure. Come on, I'll introduce you."),
	TEXT("I'm going that way. Walk with me."),
	TEXT("I can spare a minute. This way.")
};
inline constexpr const TCHAR* CallBack[] = {
	TEXT("Over here! I'll wait for you."),
	TEXT("Still with me? Over here."),
	TEXT("Take your time. I'll wait here.")
};
inline constexpr const TCHAR* CatchUp[] = {
	TEXT("There you are."),
	TEXT("Right, on we go."),
	TEXT("Ready?")
};
inline constexpr const TCHAR* AtDoor[] = {
	TEXT("Here we are. I'll leave you to it."),
	TEXT("Hey, I've got someone here to see you."),
	TEXT("This one's looking for you. See you later.")
};
inline constexpr const TCHAR* Goodbye = TEXT("I need to get back. You've still got the directions.");
inline constexpr const TCHAR* Gone = TEXT("Looks like they've stepped out. Sorry about that.");
inline constexpr const TCHAR* Welcome = TEXT("I saw you two coming over. What can I do for you?");
inline constexpr const TCHAR* Check = TEXT("Everything all right? We can stop for a minute.");
}
