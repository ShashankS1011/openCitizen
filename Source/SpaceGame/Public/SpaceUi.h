#pragma once

#include "CoreMinimal.h"
#include "SpacePaint.h"

/**
 * The look of the game's panels: one palette, one set of shapes, one set of pictures, used by
 * every menu, inventory and status page so that they read as one instrument.
 *
 * Everything is drawn with FSpacePaint in the layout's own units (a 1080-line screen), so it is
 * sharp at any size.
 */
namespace SpaceUi
{
	// The palette. Cyan glass is the ship's own voice; amber is what is yours or chosen; red is harm.
	inline const FLinearColor Glass(0.42f, 0.95f, 1.f, 0.96f);
	inline const FLinearColor GlassDim(0.42f, 0.95f, 1.f, 0.5f);
	inline const FLinearColor GlassFaint(0.42f, 0.95f, 1.f, 0.16f);
	inline const FLinearColor Amber(1.f, 0.7f, 0.22f, 0.97f);
	inline const FLinearColor Red(1.f, 0.3f, 0.22f, 0.97f);
	inline const FLinearColor Green(0.42f, 0.95f, 0.5f, 0.97f);
	inline const FLinearColor Ink(0.9f, 0.96f, 1.f, 0.96f);
	inline const FLinearColor InkDim(0.72f, 0.82f, 0.9f, 0.62f);
	inline const FLinearColor Deep(0.012f, 0.03f, 0.042f, 0.95f);
	inline const FLinearColor Deeper(0.006f, 0.014f, 0.02f, 0.97f);

	// Track UI-SC unified Star-Citizen semantic state tokens shared by cockpit MFDs, world screens, and menus.
	inline const FLinearColor Nominal(0.34f, 0.90f, 1.00f, 0.96f);
	inline const FLinearColor Active(0.95f, 0.98f, 1.00f, 0.98f);
	inline const FLinearColor Caution(1.00f, 0.72f, 0.20f, 0.97f);
	inline const FLinearColor Fault(1.00f, 0.24f, 0.22f, 0.97f);
	inline const FLinearColor Offline(0.26f, 0.31f, 0.38f, 0.85f);
	inline const FLinearColor ScreenBg(0.010f, 0.022f, 0.034f, 0.98f);

	SPACEGAME_API FLinearColor Fade(const FLinearColor& Colour, float Alpha);
	/** From red through amber to green as a share goes from 0 to 1. */
	SPACEGAME_API FLinearColor Health(double Share);

	/** A rectangle whose colour runs from one at the top to another at the bottom, or left to right. */
	SPACEGAME_API void Gradient(const FSpacePaint& Paint, float X, float Y, float W, float H, const FLinearColor& First, const FLinearColor& Second, bool bAcross = false);

	/**
	 * A panel: a dark pane of glass with two opposite corners cut off, a thin bright edge and
	 * ticks at the corners. Cut is how much of each cut corner is taken, in units.
	 */
	SPACEGAME_API void Panel(const FSpacePaint& Paint, float X, float Y, float W, float H, float Cut = 18.f, const FLinearColor& Edge = GlassDim, float Alpha = 1.f);
	/** A lighter card inside a panel. */
	SPACEGAME_API void Card(const FSpacePaint& Paint, float X, float Y, float W, float H, const FLinearColor& Edge, float Alpha = 1.f);

	/** A key cap with its legend, and the words beside it. Returns the width used. */
	SPACEGAME_API float Key(const FSpacePaint& Paint, const FString& Legend, const FString& Words, float X, float Y, float Alpha = 1.f);

	/**
	 * While one of these is alive the shapes below are drawn as the menus have them: words as they are written instead of
	 * spaced capitals, key caps of the view on foot, smooth bars. For the drawings that pages bring along (a ship's plan, a
	 * faction's ties), which the cockpit's displays share and keep in their own look.
	 */
	struct SPACEGAME_API FMenuLook
	{
		FMenuLook();
		~FMenuLook();
		FMenuLook(const FMenuLook&) = delete;
		FMenuLook& operator=(const FMenuLook&) = delete;
	};
	/** Words written all in capitals as a sentence has them; short ones (NAV, HUD) and mixed ones stay. */
	SPACEGAME_API FString Sentence(const FString& Words);
	/** Names written all in capitals ("PORT MERIDIAN") as names are written; mixed ones and short codes stay. */
	SPACEGAME_API FString Proper(const FString& Name);

	/** A meter: a track of small segments, filled from the left. */
	SPACEGAME_API void Meter(const FSpacePaint& Paint, float X, float Y, float W, float H, double Share, const FLinearColor& Colour, int32 Segments = 0);

	/** Words broken over lines to fit a width. Returns the height used. */
	SPACEGAME_API float Wrapped(const FSpacePaint& Paint, const FString& Words, float X, float Y, float W, float Size, const FLinearColor& Colour, float LineGap = 1.32f,
		FSpacePaint::EStyle Style = FSpacePaint::Regular, int32 MaxLines = 12);

	/** Small capitals with their letters spaced: a label. Returns its width. */
	SPACEGAME_API float Label(const FSpacePaint& Paint, const FString& Words, float X, float Y, float Size, const FLinearColor& Colour, FSpacePaint::EAlign Align = FSpacePaint::Left);

	/**
	 * A picture for a kind of thing, drawn in lines in a square of Size units whose top left is
	 * (X, Y): "pistol", "rifle", "reactor", "shield", "engine", ... (see the table in SpaceUi.cpp).
	 * An unknown name draws a plain box.
	 */
	SPACEGAME_API void Glyph(const FSpacePaint& Paint, const FString& Name, float X, float Y, float Size, const FLinearColor& Colour, float Thick = 0.f);
	/** Every glyph there is, for a sheet of them. */
	SPACEGAME_API TArray<FString> GlyphNames();
}
