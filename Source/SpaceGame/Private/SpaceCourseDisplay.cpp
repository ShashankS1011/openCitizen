#include "SpaceCourseDisplay.h"

#include "SpacePaint.h"
#include "SpaceShip.h"
#include "SpaceShipCourse.h"
#include "SpaceUi.h"

namespace SpaceCourseDisplay
{
	using FP = FSpacePaint;
	using planet::Vec3d;
	using spaceflight::course::Event;
	using spaceflight::course::Gate;
	using spaceflight::course::Legs;
	using spaceflight::course::Approach;
	using spaceflight::course::Advice;
	using spaceflight::course::Guidance;
	using spaceflight::course::Visor;
	using SpaceUi::Fade;

	namespace
	{
		const FLinearColor Cyan(.15f, .93f, 1.f, .96f);
		const FLinearColor Mint(.37f, 1.f, .66f, .98f);
		const FLinearColor Pace(1.f, .63f, .19f, .97f);
		const FLinearColor Dark(.002f, .012f, .027f, .85f);

		FString LapTime(const double Seconds)
		{
			const int32 Centiseconds = FMath::RoundToInt32(Seconds * 100.);
			return FString::Printf(TEXT("%d:%02d.%02d"), Centiseconds / 6000, (Centiseconds / 100) % 60, Centiseconds % 100);
		}

		// Thin, dark-edged strokes for both sunlit cloud decks and vacuum.
		struct FProjection
		{
			const FP& Paint;
			const ASpaceShip& Ship;
			const FSpaceShipCourse& Run;
			float W;
			float H;
			TFunctionRef<bool(const FVector&, FVector2D&)> Project;
			Approach Forecast;
			Visor Canopy;
			Visor Readout[2];

			bool Covered(const FVector2D& P) const
			{
				for (const auto& Box : Readout)
				{
					if (P.X>Box.Left && P.X<Box.Right && P.Y>Box.Top && P.Y<Box.Bottom) { return true; }
				}
				return false;
			}

			bool Visible(const FVector2D& P) const
			{
				return P.X>Canopy.Left && P.X<Canopy.Right && P.Y>Canopy.Top && P.Y<Canopy.Bottom && !Covered(P);
			}

			bool Locate(const Vec3d& PointM, FVector2D& Out) const
			{
				return Project(Run.ToWorld(PointM), Out) && Out.X > -W && Out.X < W*2. && Out.Y > -H && Out.Y < H*2.;
			}

			void Stroke(const FVector2D& A, const FVector2D& B, const FLinearColor& Tint, const float Width) const
			{
				double Start=0., Finish=1.;
				if (!Canopy.Clip(A.X,A.Y,B.X,B.Y,Start,Finish)) { return; }
				const auto Draw = [&](const double From, const double To)
				{
					if (To<=From) { return; }
					const FVector2D First = A+(B-A)*From;
					const FVector2D Last = A+(B-A)*To;
					Paint.Line(First,Last,Fade(Dark,Tint.A*.88f),Width+2.1f);
					Paint.Line(First,Last,Tint,Width);
				};
				// Traverse the two speed and altitude cards in screen order.
				// Even a ghost trail spanning the whole view stays behind them.
				for (int32 I=0; I<2; ++I)
				{
					double In,Out;
					if (Readout[A.X<B.X ? I : 1-I].Clip(A.X,A.Y,B.X,B.Y,In,Out) && Out>Start && In<Finish)
					{
						Draw(Start,In);
						Start=Out;
						if (Start>=Finish) { return; }
					}
				}
				Draw(Start,Finish);
			}

			void Segment(const Vec3d& A, const Vec3d& B, const FLinearColor& Tint, const float Width) const
			{
				FVector2D P, Q;
				if (Locate(A, P) && Locate(B, Q))
				{
					Stroke(P, Q, Tint, Width);
				}
			}

			void Ring(const Gate& G, const int32 Ahead, const bool bFinish) const
			{
				const double RangeM = planet::length(G.CenterM - Run.Clock.LastM);
				const float Opacity = static_cast<float>(planet::smoothstep(.24, 1.08, RangeM/G.HalfWidthM));
				if (Opacity < .01f) { return; }
				const bool bActive = Ahead == 0;
				const bool bClosing = bActive && !Run.Clock.Ready() && Forecast.Aiming();
				const FLinearColor Base = bClosing && Forecast.Radius>1. ? SpaceUi::Amber :
					(bClosing && Forecast.OnMark()) || bFinish ? Mint : Cyan;
				const FLinearColor Tint = Fade(Base, Opacity * (bActive ? 1.f : Ahead == 1 ? .46f : .21f));
				const Vec3d Right = G.Right * G.HalfWidthM;
				const Vec3d Up = G.Up * G.HalfHeightM;
				const auto Rim = [&](const double Angle, const double Scale)
				{
					return G.CenterM + (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * Scale;
				};
				const int32 Edges = bActive ? 64 : 32;
				const double Step = UE_TWO_PI / Edges;
				for (int32 I = 0; I < Edges; ++I)
				{
					const double A = Step*I;
					const double B = A+Step;
					const int32 K = I % (Edges/4);
					// Leave a break for four alignment marks. The active ring has
					// an inner row of dashes denoting the scoring half-radius.
					if (K == 0 || K == Edges/4-1) { continue; }
					const bool bCap = K == 1 || K == Edges/4-2;
					Segment(Rim(A, 1.), Rim(B, 1.), Tint, bActive ? (bCap ? 6.f : 3.f) : 1.45f);
					if (bActive && Run.Recorder.Aid!=Guidance::Gates && (K%3) == 2)
					{
						const bool bCentred = bClosing && Forecast.Radius<=.5;
						Segment(Rim(A, .5), Rim(B, .5), bCentred ? Fade(Mint,Opacity) : Fade(Tint,.74f), bCentred ? 3.f : 2.f);
					}
				}
				if (!bActive) { return; }
				// The side fins rotate with the ring. A single crown on top
				// distinguishes the correct roll from an inverted crossing.
				for (const double Sign : {-1., 1.})
				{
					Segment(G.CenterM + Up*.91, G.CenterM + Up*1.09 + Right*(Sign*.07), Tint, 3.f);
					if (Run.bBeaconDrawn) { continue; }
					const Vec3d Tip = G.CenterM + Right*(Sign*.81);
					Segment(Tip, G.CenterM + Right*(Sign*1.03) + Up*.091, Tint, 3.f);
					Segment(Tip, G.CenterM + Right*(Sign*1.03) - Up*.091, Tint, 3.f);
					Segment(G.CenterM + Right*(Sign*1.15), G.CenterM + Right*(Sign*.94), Tint, 3.5f);
				}
				Segment(G.CenterM - Up*1.08, G.CenterM - Up*.95, Tint, 3.f);
			}

			void PaceShip() const
			{
				if (!Run.bReference || Run.bPilotDrawn) { return; }
				const auto& Ghost = Run.Reference;
				const Vec3d C = Ghost.PositionM;
				const Vec3d F = Ghost.Forward;
				const Vec3d U = Ghost.Up;
				const Vec3d R = planet::cross(U, F);
				FVector2D At;
				if (!Locate(C, At) || !Visible(At)) { return; }
				const double RangeM = planet::length(C - Run.Clock.LastM);
				const float Opacity = static_cast<float>(planet::smoothstep(52.,124.,RangeM)*(1.-planet::smoothstep(1190.,1590.,RangeM)));
				if (Opacity < .02f) { return; }
				const bool bBest = Run.Recorder.Source==spaceflight::course::Trace::Personal;
				const FLinearColor Light = Fade(bBest ? Mint : Pace, Opacity);
				FVector2D Bow, Left, Right;
				if (Locate(C + F*10., Bow) && Locate(C - F*5.5 - R*10., Left) && Locate(C - F*5.5 + R*10., Right))
				{
					if (Visible(Bow) && Visible(Left) && Visible(Right) && (Right-Left).SizeSquared()<165.*165.)
					{
						Paint.Triangle(Bow, Left, Right, Fade(Light,.16f));
					}
					Stroke(Bow, Left, Light, 1.7f);
					Stroke(Bow, Right, Light, 1.7f);
					FVector2D Spine;
					if (Locate(C + U*2.9 - F*6., Spine))
					{
						Stroke(Left, Spine, Light, 1.5f);
						Stroke(Right, Spine, Light, 1.5f);
						Stroke(Spine, Bow, Light, 1.2f);
					}
				}
				for (const double Sign : {-1., 1.})
				{
					const Vec3d Jet = C-F*6.+R*(Sign*4.);
					Segment(Jet,Jet-F*14.,Fade(Light,.51f),1.85f);
				}
				if (RangeM > 235. && Visible(At-FVector2D(0.,38.)))
				{
					const TCHAR* Name = bBest ? TEXT("BEST") : TEXT("PACE");
					Paint.Text(Name, At.X+1., At.Y-34., 13.f, Dark, FP::Centre, FP::Bold);
					Paint.Text(Name, At.X, At.Y-35., 13.f, Light, FP::Centre, FP::Bold);
				}
			}

			void LineGuide(const Gate& G) const
			{
				const bool bReturn = Run.Clock.Returning;
				const bool bMinimal = Run.Recorder.Aid==Guidance::Gates;
				const double LeadM = Run.Route.Vacuum ? 253. : 147.;
				const Vec3d Cue = bReturn ? G.CenterM - G.Forward*(G.HalfWidthM*2.35)
					: bMinimal ? G.CenterM
					: Run.Route.Sight(Run.Clock.Next, Run.Clock.LastM, LeadM).PositionM;
				const FVector Point = Run.ToWorld(Cue);
				FVector2D At;
				const bool bInFront = Project(Point, At);
				const FLinearColor Ink = bReturn ? SpaceUi::Amber : Mint;
				if (bInFront && Visible(At))
				{
					if (bMinimal && !bReturn) { return; }
					const FVector2D Across(9., 0.);
					const FVector2D Down(0., 9.);
					Stroke(At-Across, At-Down, Ink, 1.9f);
					Stroke(At-Down, At+Across, Ink, 1.9f);
					Stroke(At+Across, At+Down, Ink, 1.9f);
					Stroke(At+Down, At-Across, Ink, 1.9f);
					return;
				}
				const FVector Gap = Point - Ship.GetActorLocation();
				const FVector2D Mid(W*.5f, H*.5f);
				const FVector2D Direction = bInFront ? At-Mid
					: FVector2D(FVector::DotProduct(Gap, Ship.GetActorRightVector()), -FVector::DotProduct(Gap, Ship.GetActorUpVector()));
				const FVector2D Along = Direction.IsNearlyZero() ? FVector2D(1., 0.) : Direction.GetSafeNormal();
				const FVector2D Across(-Along.Y, Along.X);
				const double Reach = Along.Y>.0 ? FMath::Min(235.,(Canopy.Bottom-Mid.Y-8.)/Along.Y) : 235.;
				const FVector2D Tip = Mid + Along*Reach;
				Stroke(Tip, Tip-Along*18. + Across*11., Ink, 3.3f);
				Stroke(Tip, Tip-Along*18. - Across*11., Ink, 3.3f);
			}
		};

		void Timing(const FP& Paint, const FSpaceShipCourse& Run, const Approach& Forecast)
		{
			const auto& Clock = Run.Clock;
			const bool bEnd = Clock.Complete();
			const bool bReady = Clock.Ready();
			const float X = 28.f, Y = 111.f, Span = 339.f, Height = 163.f;
			const float L = X + 15.f, R = X + Span - 16.f;
			const FLinearColor Accent = bEnd ? Mint : Cyan;
			SpaceUi::Gradient(Paint, X, Y, Span, Height, Dark, Fade(Dark, .85f), true);
			Paint.Rect(X, Y, 2.5f, Height, Accent);
			SpaceUi::Label(Paint, Run.Route.Vacuum ? TEXT("ORBITAL CIRCUIT") : TEXT("LOCAL CIRCUIT"),
				L, Y+10.f, 13.f, Accent);
			if (Run.InSurvey())
			{
				Paint.Text(TEXT("Surveying route"), L, Y+42.f, 25.f, SpaceUi::Ink, FP::Left, FP::Bold);
				SpaceUi::Meter(Paint, L, Y+87.f, R-L, 6.f, Run.Surveyed/static_cast<double>(Legs), Accent, Legs);
				Paint.Text(TEXT("Checking terrain clearance"), L, Y+115.f, 17.f, SpaceUi::Ink);
				return;
			}
			const auto& G = Run.Route.Rings[FMath::Min(Clock.Next, Legs)];
			const double Range = planet::length(G.CenterM - Clock.LastM);
			const FString Stage = bEnd ? FString(TEXT("FINISHED")) : bReady ? FString(TEXT("START"))
				: FString::Printf(TEXT("%02d / %02d"), Clock.Next, Legs);
			Paint.Text(Stage, R, Y+8.f, 16.f, SpaceUi::Ink, FP::Right, FP::Mono);
			for (int32 I = 0; I < Legs; ++I)
			{
				const FLinearColor Tint = Clock.Results[I] == Event::Matched ? Mint
					: Clock.Results[I] == Event::Missed ? SpaceUi::Amber : Clock.Results[I] == Event::Cleared ? SpaceUi::Ink
					: I+1 == Clock.Next ? Cyan : Fade(SpaceUi::Glass, .20f);
				Paint.Rect(L + I*22.f, Y+35.f, 19.f, 4.f, Tint);
			}
			Paint.Text(LapTime(Clock.Score()), L, Y+44.f, 33.f, SpaceUi::Ink, FP::Left, FP::Mono);
			if (Clock.Next > 1)
			{
				const double Behind = Run.Recorder.Behind(Clock);
				const FString Split = FString::Printf(TEXT("%+.2f s"), Behind);
				Paint.Text(Split, R, Y+50.f, 24.f, Behind <= 0. ? Mint : Pace, FP::Right, FP::Mono);
			}
			else
			{
				Paint.Text(FString::Printf(TEXT("%.1f KM"), Run.Route.LengthM * .001), R, Y+55.f, 18.f, Cyan, FP::Right, FP::Mono);
			}
			const bool bBest = Run.Recorder.Source==spaceflight::course::Trace::Personal;
			const FString Goal = bBest ? FString(TEXT("GHOST  "))+LapTime(Run.Recorder.Best.Score)
				: FString(TEXT("PACE   "))+LapTime(Run.Route.Time());
			Paint.Text(Goal,L,Y+88.f,15.f,bBest ? Mint : Pace,FP::Left,FP::Mono);
			if (bEnd)
			{
				const TCHAR* Medal = Clock.Medal() == 3 ? TEXT("GOLD") : Clock.Medal() == 2 ? TEXT("SILVER") : TEXT("BRONZE");
				const FLinearColor Badge = Clock.Medal() == 3 ? Pace : Clock.Medal() == 2 ? SpaceUi::Ink : FLinearColor(.94f, .54f, .38f);
				SpaceUi::Label(Paint, Medal, R, Y+88.f, 16.f, Badge, FP::Right);
				Paint.Text(FString::Printf(TEXT("%d ALIGNED     %d MISSED     +%.0f S"), Clock.Matched, Clock.Misses, Clock.PenaltySec),
					L, Y+112.f, 15.f, SpaceUi::Ink, FP::Left, FP::Mono);
				Paint.Text((Run.bPersonalBest ? FString(TEXT("NEW BEST   ")) : FString(TEXT("BEST   "))) + LapTime(Run.BestSec),
					L, Y+135.f, 15.f, Mint, FP::Left, FP::Bold);
				return;
			}

			const FString Distance = Range < 1000. ? FString::Printf(TEXT("%.0f M"), Range) : FString::Printf(TEXT("%.2f KM"), Range*.001);
			Paint.Text(Distance, R, Y+88.f, 16.f, SpaceUi::Ink, FP::Right, FP::Mono);
			const bool bUpdate = Clock.Next > 1 && Clock.ElapsedSec - Clock.LastGateSec < 1.35;
			const bool bMinimal = Run.Recorder.Aid==Guidance::Gates;
			const bool bClosing = !bMinimal && Forecast.Aiming() && !Clock.Returning && !bReady;
			const FString Detail = Clock.Returning ? FString(TEXT("TURN BACK TO REJOIN"))
				: bReady ? FString::Printf(TEXT("THROUGH START AT %.0f M/S"), Run.Route.Vacuum ? 177. : 103.)
				: bUpdate ? Clock.LastEvent == Event::Matched ? FString(TEXT("BANK MATCHED"))
					: Clock.LastEvent == Event::Missed ? FString(TEXT("MISSED    +4.00 S")) : FString(TEXT("GATE CLEARED"))
				: bClosing ? Forecast.OnMark() ? FString(TEXT("ON TARGET")) : Forecast.Radius>1. ? FString(TEXT("OUTSIDE RING"))
					: Forecast.Radius>.5 ? FString(TEXT("OUTER RING")) : FString(TEXT("CENTRED"))
				: FString::Printf(TEXT("%d ALIGNED    %d MISSED"), Clock.Matched, Clock.Misses);
			const FLinearColor DetailInk = Clock.Returning || (bUpdate && Clock.LastEvent == Event::Missed)
				|| (bClosing && !bUpdate && Forecast.Radius>1.) ? SpaceUi::Amber : bUpdate || Forecast.OnMark() ? Mint : SpaceUi::Ink;
			Paint.Text(Detail, L, Y+110.f, 15.f, DetailInk, FP::Left, FP::Bold);
			if (bClosing && !bUpdate)
			{
				Paint.Text(FString::Printf(TEXT("%.2f S"),Forecast.Seconds),R,Y+110.f,15.f,DetailInk,FP::Right,FP::Mono);
			}
			const int32 Correction = FMath::RoundToInt32(FMath::Abs(FMath::RadiansToDegrees(Forecast.RollRad)));
			const FString Attitude = Correction < 4 ? FString(TEXT("ROLL SET")) :
				FString::Printf(TEXT("ROLL %s %d°"),Forecast.RollRad>0. ? TEXT("R") : TEXT("L"),Correction);
			Paint.Text(bMinimal ? FString(TEXT("GATES")) : Attitude,L,Y+135.f,15.f,Forecast.Aligned ? Mint : Cyan,FP::Left,FP::Mono);
			const bool bCoach = Run.Recorder.Aid==Guidance::Coach && !Clock.Returning && !bReady;
			const bool bBrake = bCoach && Run.Corner.Call==Advice::Brake;
			const bool bEase = bCoach && Run.Corner.Call==Advice::Ease;
			const TCHAR* Word = !bCoach ? TEXT("LIMIT") : bBrake ? TEXT("BRAKE") : bEase ? TEXT("EASE") : TEXT("TARGET");
			const auto Target = FString::Printf(TEXT("%s %.0f M/S"),Word,bCoach ? Run.Corner.TargetMps : Run.Route.LimitMps());
			Paint.Text(Target,R,Y+135.f,15.f,bBrake ? FLinearColor(1.f,.31f,.13f) : bEase ? Pace : SpaceUi::Ink,FP::Right,FP::Mono);
		}
	}

	void Draw(const FP& Paint, const ASpaceShip& Ship, const FSpaceShipCourse& Run,
		const float Width, const float Height, TFunctionRef<bool(const FVector&, FVector2D&)> Project)
	{
		Approach Forecast;
		if (!Run.InSurvey() && !Run.Clock.Complete())
		{
			const int32 Next = Run.Clock.Next;
			Forecast = Run.Route.Rings[Next].Read(Run.Clock.LastM,Run.Direction(Ship.Velocity()*.01),
				Run.Direction(Ship.GetActorRightVector()), Run.Direction(Ship.GetActorUpVector()));
			const double Blend = Ship.ShipViewBlendAlpha();
			const double Mid = Width*.5;
			const double Offset = FMath::Min(Mid*.41,375.);
			const double TopY = Height*.5-90.-42.*Blend;
			const FProjection View{Paint,Ship,Run,Width,Height,Project,Forecast,
				{24.,104.,Width-24.,Height*(.643+.106*Blend)},
				{{Mid-Offset-238.,TopY-2.,Mid-Offset+4.,TopY+161.},
				 {Mid+Offset-4.,TopY-2.,Mid+Offset+238.,TopY+161.}}};
			if (!Run.Clock.Returning)
			{
				const int32 LookAhead = Run.Recorder.Aid==Guidance::Gates ? 0 : Run.bBeaconDrawn ? 1 : 2;
				for (int32 I = FMath::Min(Next+LookAhead, Legs); I >= Next; --I)
				{
					View.Ring(Run.Route.Rings[I], I-Next, I == Legs);
				}
			}
			View.PaceShip();
			View.LineGuide(Run.Route.Rings[Next]);
		}
		Timing(Paint,Run,Forecast);
	}
}
