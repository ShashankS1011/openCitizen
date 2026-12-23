#pragma once

#include "CoreMinimal.h"
#include "SpacePaint.h"

/** What the view on foot is drawn with: words that read over anything without a box behind them, soft shade, smooth solids, the guns. */
namespace SpaceHudArt
{
	/** Words with a faint dark edge of their own. Returns their width. */
	float Words(const FSpacePaint& Paint, const FString& Text, float X, float Y, float Size, const FLinearColor& Colour, FSpacePaint::EAlign Align = FSpacePaint::Left,
		FSpacePaint::EStyle Style = FSpacePaint::Medium, int32 Tracking = 0);
	/** Shade under words: dark in the middle and gone at the edges, never seen as a shape. The rectangle is the words'; Feather is how far it runs out. */
	void Shade(const FSpacePaint& Paint, float X, float Y, float W, float H, float Alpha, float Feather = 46.f);
	/** Any convex shape, corners in order, with smooth edges. */
	void Solid(const FSpacePaint& Paint, TConstArrayView<FVector2D> Corners, const FLinearColor& Colour);
	/** A rectangle with rounded corners. */
	void Round(const FSpacePaint& Paint, float X, float Y, float W, float H, float Radius, const FLinearColor& Colour);
	/** The key to press: a small light cap with a dark letter. X is its left edge, Y its middle. Returns its width. */
	float Cap(const FSpacePaint& Paint, const FString& Letter, float X, float Y, float Size, float Alpha);
	/** The outline of a gun, W wide, its middle at Y. */
	void Gun(const FSpacePaint& Paint, bool bRifle, float X, float Y, float W, const FLinearColor& Colour);
	/** Height of the gun's outline for a width. */
	float GunHeight(bool bRifle, float W);
	/** Lines the words break into at this size and width. */
	TArray<FString> Broken(const FSpacePaint& Paint, const FString& Text, float Size, float W, FSpacePaint::EStyle Style, int32 Most = 3);
	/** Something said: the speaker small, their words under, no box. Bottom is the foot of the last line. Every caption in the game uses it. */
	void Speech(const FSpacePaint& Paint, float Middle, float Bottom, const FString& Who, const FString& Text, float Alpha);
}
