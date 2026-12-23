#pragma once

#include "CoreMinimal.h"

class UCanvas;
class UTexture;

/**
 * Draws instrument pictures on a canvas: the screen (the head-up display and the map) or one of
 * the ship's own displays. Everything is laid out in the drawing's own units and scaled by Unit
 * to picture elements, so one drawing serves any size; text is real type, sharp at every size.
 */
struct SPACEGAME_API FSpacePaint
{
	enum EStyle { Regular, Bold, Light, Mono, Medium, Narrow }; // (Narrow: bold and condensed, for small labels)
	enum EAlign { Left, Centre, Right };

	UCanvas* Canvas = nullptr;
	float Unit = 1.f;
	FVector2D Origin = FVector2D::ZeroVector; // picture elements

	FSpacePaint(UCanvas* InCanvas, const float InUnit, const FVector2D& InOrigin = FVector2D::ZeroVector)
		: Canvas(InCanvas), Unit(InUnit), Origin(InOrigin)
	{
	}

	void Rect(float X, float Y, float W, float H, const FLinearColor& Colour) const;
	void Frame(float X, float Y, float W, float H, const FLinearColor& Colour, float Thick = 1.5f) const;
	void Line(float X0, float Y0, float X1, float Y1, const FLinearColor& Colour, float Thick = 1.5f) const;
	void Line(const FVector2D& A, const FVector2D& B, const FLinearColor& Colour, float Thick = 1.5f) const { Line(A.X, A.Y, B.X, B.Y, Colour, Thick); }
	/** An arc of a circle, angles in degrees clockwise from the top; a whole circle by default. */
	void Arc(float X, float Y, float Radius, const FLinearColor& Colour, float Thick = 1.5f, float FromDeg = 0.f, float ToDeg = 360.f, float DashDeg = 0.f) const;
	void Disc(float X, float Y, float Radius, const FLinearColor& Colour) const;
	void Triangle(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& Colour) const;
	/** Words. Size is the height of the type in the drawing's units. Returns their width. */
	float Text(const FString& Words, float X, float Y, float Size, const FLinearColor& Colour, EAlign Align = Left, EStyle Style = Regular, int32 Tracking = 0) const;
	/** Tracking spreads the letters, in thousandths of the type's size. */
	float Measure(const FString& Words, float Size, EStyle Style = Regular, int32 Tracking = 0) const;
	/** A triangle with a colour of its own at each corner. */
	void Triangle(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& ColourA, const FLinearColor& ColourB, const FLinearColor& ColourC) const;
	void Picture(UTexture* Texture, float X, float Y, float W, float H, const FLinearColor& Tint = FLinearColor::White, float U0 = 0.f, float V0 = 0.f,
		float U1 = 1.f, float V1 = 1.f) const;
	/** A bar: a faint track, filled from the left. */
	void Bar(float X, float Y, float W, float H, double Fill, const FLinearColor& Colour) const;
};
