#pragma once

// Verbatim spoken replies, shared by the service page and the voice export.
// The brass self-service terminal uses the same information as silent text.
namespace SpaceTernSpeech
{
	inline constexpr const TCHAR* Welcome = TEXT("Welcome to Tern House. After a room, or just in for a look around?");
	inline constexpr const TCHAR* Offer = TEXT("Two rooms are free. We keep a hundred and twenty credits against the key. You get it all back when you check out.");
	inline constexpr const TCHAR* West = TEXT("Two oh one is yours. Take the stairs on the right, go up one floor and follow the blue runner to the far end.");
	inline constexpr const TCHAR* East = TEXT("Three oh two is yours. Two floors up, turn left on the red runner and take the first door.");
	inline constexpr const TCHAR* Balance = TEXT("I'm afraid I need the full deposit for the key. You're welcome to use the library and the roof garden.");
	inline constexpr const TCHAR* Existing = TEXT("There's already a key in your name. Any Tern House desk can take it back and return the deposit.");
	inline constexpr const TCHAR* Restricted = TEXT("Someone's staying in that room. Please leave the door shut.");
	inline constexpr const TCHAR* Receipt = TEXT("That's the key back and your whole deposit returned. Safe travels.");
	inline constexpr const TCHAR* Cancel = TEXT("I'll take care of the search from here. Your whole deposit is back in your account.");
	inline constexpr const TCHAR* Ask = TEXT("Our last guest left a photographic plate behind. Look on the leather case by your window. The label says First Light.");
	inline constexpr const TCHAR* Looking = TEXT("The case is on the writing desk, straight ahead as you come in. Look for a little brass plate on top.");
	inline constexpr const TCHAR* Found = TEXT("Could you run it through the restoration bench in the photo lab? Third floor, opposite the guest rooms. Bring the print back here.");
	inline constexpr const TCHAR* Developed = TEXT("Did anything come out? I've got an envelope here for the family.");
	inline constexpr const TCHAR* Returned = TEXT("Oh, that's the first mail boat under the bridge. See that tiny light in the wheelhouse? Her mother was at the helm. I'll get this to her today.");
	inline constexpr const TCHAR* Reunion = TEXT("She asked if we could leave the picture up. You can still see it in the lab.");
	inline constexpr const TCHAR* OtherDesk = TEXT("You'll want the desk where you checked in. I can take your key back here, but they'll have to finish the search without you.");
	inline constexpr const TCHAR* Facilities = TEXT("Breakfast is on the left as you come in. The pilots meet across the hall. Upstairs you'll find the library, the photo lab and the roof garden.");
	inline constexpr const TCHAR* Changed = TEXT("Let me check the ledger again. Nothing else has been charged.");
}

