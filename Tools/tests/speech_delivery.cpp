#include "SpaceSpeech.h"
#include "SpaceTalkFocus.h"

#include <cassert>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <vector>

namespace
{
	using namespace SpaceSpeech;

	void Turns()
	{
		const auto First = FReply::Next(nullptr, 27u, -2.f, false, false);
		const auto Cut = FReply::Next(&First, 27u, -1.f, false, false);
		const auto Wait = FReply::Next(&First, 27u, 3.f, false, false);
		assert(First.Cut == 0.f && First.Wait == 0.f && Cut.Cut == 1.f && Wait.Wait == 1.f);
		FCue Back, Forward;
		Back.bConversation = Forward.bConversation = true;
		Cut.Apply(Back, .25f, 3.f, 200u);
		Wait.Apply(Forward, .25f, 3.f, 200u);
		assert(Back.Pitch > 0.f && Forward.Pitch < 0.f && Back.Lean > 0.f && Forward.Lean < 0.f);
		assert(Back.bLeadRight && Back.bLeadRight == Forward.bLeadRight);
		FCue Playback;
		Playback.bConversation = true;
		FReply{}.Apply(Playback, .25f, 3.f, 200u);
		assert(!Playback.bAddressed && Playback.Brow == 0.f && !Playback.HasPosture());

		const auto Wary = FReply::Next(nullptr, 27u, 0.f, false, true);
		const auto Warm = FReply::Next(nullptr, 27u, 0.f, true, false);
		FCue Question, Nod;
		Question.bConversation = Nod.bConversation = true;
		Wary.Apply(Question, 3.76f, 3.f, 0u);
		Warm.Apply(Nod, 3.76f, 3.f, 0u);
		assert(Question.Pitch > 0.f && Nod.Pitch < 0.f);
		for (double D = 95.; D <= 330.; D += 5.)
		{
			using Lens = SpaceTalkFocus::FLens;
			const double Width = Lens::SpeakingSpanCm(D);
			assert(Width > Lens::SpanCm(D, 0.) && Width <= 179.);
			const double Eye = .5 - (Lens::SpeakingDrop + 3.2/Width)*16./9.;
			assert(Eye > .24 && Eye < .28 && Eye - 13./Width*16./9. > .07);
		}
	}

	void CloseSpeakingFrame()
	{
		using Lens = SpaceTalkFocus::FLens;
		using Vec = std::array<double, 3>;
		// Reproject the recorded palm and eye pixels from the close listener
		// take. The camera origin is unchanged so depth is immaterial.
		for (double Distance = 76.; Distance <= 86.; Distance += 1.)
		{
			const double Height = 2.8;
			const double Range = std::hypot(Height, Distance);
			const auto Camera = [=](bool Expand)
			{
				const auto LensFrame = Lens::SpeakingFrame(Range, Expand);
				const double Side = LensFrame.SpanCm * LensFrame.Side;
				const double Az = std::atan2(Side, Distance);
				const double El = std::atan2(Height - LensFrame.Drop * LensFrame.SpanCm, std::hypot(Distance, Side));
				const double Field = std::min(LensFrame.SpanCm / Range, 2. * std::tan(LensFrame.LimitDeg * .00872664626));
				return std::array<Vec, 3>{
					Vec{std::cos(Az)*std::cos(El), std::sin(Az)*std::cos(El), std::sin(El)},
					Vec{-Field*std::sin(Az), Field*std::cos(Az), 0.},
					Vec{-Field*std::cos(Az)*std::sin(El), -Field*std::sin(Az)*std::sin(El), Field*std::cos(El)}};
			};
			const auto A = Camera(false), B = Camera(true);
			const auto Dot = [](Vec U, Vec V) { return U[0]*V[0] + U[1]*V[1] + U[2]*V[2]; };
			const auto Inside = [&](double X, double Y, bool Eye)
			{
				Vec Ray{};
				for (int I = 0; I < 3; ++I)
				{
					Ray[I] = A[0][I] + (X-.5)*A[1][I] + (.5-Y)*(9./16.)*A[2][I];
				}
				const double Denom = Dot(Ray,B[0]) * Dot(B[1],B[1]);
				const double U = .5 + Dot(Ray,B[1])/Denom, V = .5 - (16./9.) * Dot(Ray,B[2])/Denom;
				return Eye ? U>.30 && U<.39 && V>.20 && V<.28 : U>.045 && U<.555 && V>.10 && V<.70;
			};
			assert(Inside(.3316, .2310, true));
			assert(Inside(.4309, .7052, false) && Inside(.4294, .7073, false) && Inside(.4293, .7170, false));
			assert(Inside(.0642, .7174, false));
		}
		for (double D = 45.; D < 315.; D += .25)
		{
			const auto Old = Lens::SpeakingFrame(D, false), Now = Lens::SpeakingFrame(D, true);
			assert(Old.SpanCm == Lens::SpeakingSpanCm(D) && Old.Side == .147 && Old.Drop == .116 && Old.LimitDeg == 78.f);
			if (D >= 143.) { assert(Old.SpanCm == Now.SpanCm && Old.Side == Now.Side && Old.Drop == Now.Drop); }
			assert(std::abs(Now.SpanCm - Lens::SpeakingFrame(D+.25, true).SpanCm) < .47);
		}
	}

	void FieldConversation()
	{
		using Lens = SpaceTalkFocus::FLens;
		for (double Hz : {12., 24., 30., 60., 120.})
		{
			double Phase = 0.;
			for (int I = 0; I < Hz * .8; ++I)
			{
				Phase = Lens::AdvanceHands(Phase,false,std::min(1.,I*3.6/Hz),1./Hz);
				assert(Phase == 0.); // Occupied hands at a physical counter.
			}
			assert(Lens::AdvanceHands(0.,true,.25,1./Hz) == 1.);
			for (int I = 0; I < 2 * Hz; ++I)
			{
				const double Before = Lens::HandShare(Phase);
				// Hands come free after the opening, then a turn is cut and replayed.
				Phase = Lens::AdvanceHands(Phase,I == 0,1.,I==3 ? .18 : 1./Hz);
				const double Share = Lens::HandShare(Phase);
				assert(Share >= Before && Share-Before < .29 && Share <= 1.);
				if (I > .56*Hz) { assert(Share == 1.); }
			}
		}

		// #283 on build 16, where the grower's trade menu vetoed a
		// free-hand composition. Reproject the same camera rays for the
		// two different hands used during the first line and the replay.
		for (double Distance = 124.; Distance <= 168.; Distance += .5)
		for (double Height : {-16., -3., 8.})
		{
			using Vec = std::array<double,3>;
			const double Range = std::hypot(Distance,Height);
			const auto Basis = [=](double Span, double Side, double Drop)
			{
				const double A = std::atan2(Span*Side,Distance);
				const double B = std::atan2(Height-Span*Drop,std::hypot(Distance,Span*Side));
				return std::array<Vec,3>{
					Vec{std::cos(A)*std::cos(B),std::sin(A)*std::cos(B),std::sin(B)},
					Vec{-std::sin(A),std::cos(A),0.},
					Vec{-std::cos(A)*std::sin(B),-std::sin(A)*std::sin(B),std::cos(B)}};
			};
			const double Old = Lens::SpanCm(Range,0.);
			const auto Frame = Lens::SpeakingFrame(Range,true);
			const auto A = Basis(Old,.147,.06), B = Basis(Frame.SpanCm,Frame.Side,Frame.Drop);
			const auto Project = [&](double X, double Y)
			{
				Vec Ray{};
				for (int I = 0; I < 3; ++I)
				{
					Ray[I] = A[0][I] + ((X-.5)*A[1][I] + (.5-Y)*(9./16.)*A[2][I])*Old/Range;
				}
				const auto Dot = [&](Vec V) { return Ray[0]*V[0] + Ray[1]*V[1] + Ray[2]*V[2]; };
				const double Scale = Range / (Dot(B[0]) * Frame.SpanCm);
				return std::array<double,2>{.5 + Scale*Dot(B[1]),.5 - (16./9.)*Scale*Dot(B[2])};
			};
			const auto Eye = Project(.3517,.3453);
			assert(Eye[0]>.32 && Eye[0]<.38 && Eye[1]>.22 && Eye[1]<.29);
			for (const auto Hand : {Project(.4337,.7925), Project(.4326,.7832), Project(.4299,.7930), Project(.4314,.7782), Project(.0922,.7828)})
			{
				assert(Hand[0]>.045 && Hand[0]<.555 && Hand[1]>.10 && Hand[1]<.70);
			}
		}
	}

	void ReplyHands()
	{
		int First[4] = {};
		const auto Same = [](const FStroke& A, const FStroke& B)
		{
			return A.Take == B.Take && A.Hands == B.Hands && A.Time == B.Time &&
				A.Weight == B.Weight && A.Lift == B.Lift && A.Sweep == B.Sweep;
		};
		for (std::uint32_t Speaker = 0; Speaker < 1024; ++Speaker)
		{
			FReply Last;
			int Broad = 0, Offered = 0;
			EHands Previous = EHands::Legacy;
			for (int Turn = 0; Turn < 6; ++Turn)
			{
				const auto Reply = FReply::Next(&Last, Speaker, Turn % 2 ? -1.f : 3.f, true, false);
				FCue Source;
				Source.bConversation = Source.bHandsFree = true;
				Source.HandTime = Source.StrokeAt = .62f;
				Source.HandDuration = 2.1f;
				Source.Energy = .87f;
				FCue Cue = Source;
				Reply.Apply(Cue, .62f, 4.8f, 901u);
				const auto A = Stroke(Cue, false, true, false);
				assert(A.Hands != Previous && A.Weight > .8f);
				if (Turn == 0) { ++First[static_cast<int>(A.Hands)]; }
				Broad += A.Hands == EHands::Both;
				if (A.Sweep != 0.f)
				{
					assert(A.Hands == EHands::Right && A.Take == ETake::BenchL && A.Time == 11.53f);
					assert(A.Sweep >= -.43f && A.Sweep < 0.f);
					FCue Quiet = Cue;
					Quiet.Energy = .23f;
					assert(Stroke(Quiet, false, true, false).Sweep == 0.f);
					++Offered;
				}
				FCue Echo = Source;
				auto Replay = Reply;
				Replay.Cut = Replay.Wait = 0.f;
				Replay.Apply(Echo, .62f, 4.8f, 901u);
				assert(Same(A, Stroke(Echo, false, true, false)));
				assert(Stroke(Cue, false, true, false, false).Hands == EHands::Both);
				assert(Same(Stroke(Cue, true, true, false), Stroke(Cue, true, true, false, false)));
				assert(Same(Stroke(Cue, false, false, true), Stroke(Cue, false, false, true, false)));
				Cue.bAnswer = true;
				assert(Stroke(Cue, false, true, false).Hands == (Cue.bLeadRight ? EHands::Left : EHands::Right));
				Cue.bHandsFree = false;
				assert(Stroke(Cue, false, true, false).Weight == 0.f);
				Last = Reply;
				Previous = A.Hands;
			}
			assert(Broad == 2 && Offered == 1);
		}
		for (int Arm = 1; Arm <= 3; ++Arm) { assert(First[Arm] > 250 && First[Arm] < 430); }
	}

	struct FSample
	{
		int Clip = 0;
		float Time = 0.f;
		float Weight = 0.f;
		EHands Hands = EHands::Legacy;
		float Lift = 0.f;
		float Sweep = 0.f;
	};

	void ReplayDuringStroke()
	{
		for (const bool Seated : {false,true})
		for (const bool Right : {false,true})
		for (const float Hz : {12.f, 24.f, 30.f, 60.f, 144.f})
		for (const float Cut : {.24f,.46f,.61f,.79f,1.18f})
		{
			FCue Cue;
			Cue.bHandsFree = Cue.bConversation = Cue.bAddressed = true;
			Cue.HandDuration = 2.18f;
			Cue.StrokeAt = .61f;
			Cue.Opening = 1;
			Cue.Energy = .78f;
			Cue.bLeadRight = Right;
			FSample Previous;
			float Peak = 0.f;
			for (int I = 0; I <= 4*Hz; ++I)
			{
				const float T = I/Hz;
				Cue.HandTime = T < Cut ? T : T-Cut;
				const auto S = Stroke(Cue,Seated,true,false);
				FSample Next;
				if (S.Weight > .001f) { Next = {1+static_cast<int>(S.Take), S.Time, S.Weight, S.Hands, S.Lift, S.Sweep}; }
				Transition(Next,Previous,1.f/Hz);
				assert(std::abs(Next.Weight-Previous.Weight)*Hz <= 2.651f);
				if (Previous.Weight > .001f)
				{
					assert(Next.Hands == Previous.Hands && Next.Clip == Previous.Clip);
					assert(Next.Time >= Previous.Time-.04f && Next.Time <= Previous.Time+.23f);
				}
				if (T > Cut+.45f) { Peak = std::max(Peak,Next.Weight); }
				Previous = Next;
			}
			assert(Peak > (Seated ? .6f : .72f) && Previous.Weight == 0.f);
		}
	}

	void ReplyMotion(const FTrack& Track, int N)
	{
		const auto First = FReply::Next(nullptr, static_cast<std::uint32_t>(N) * 1664525u, 0.f, false, false);
		const bool Seated = N%2 == 0;
		const bool Wary = N%5 == 0;
		const auto Reply = FReply::Next(&First, 0u, N%3 == 0 ? -1.f : N%3 == 1 ? 3.f : 0.f, !Wary, Wary);
		const float Hz = N%7 == 0 ? 18.f : N%7 == 1 ? 70.f : 30.f;
		FSample Last;
		FCue Previous;
		for (int Frame = 0; Frame < (Track.Duration + 1.6f)*Hz; ++Frame)
		{
			const float Time = Frame/Hz;
			FCue Cue = Track.Sample(Time,true);
			const FCue Original = Cue;
			Reply.Apply(Cue, Time, Track.Duration, Track.LineSeed);
			assert(Cue.bAddressed && Cue.HandTime == Original.HandTime && Cue.StrokeAt == Original.StrokeAt);
			assert(Cue.Brow >= 0.f && Cue.Brow <= 1.f && std::abs(Cue.Glance) <= 1.f);
			assert(std::abs(Cue.Pitch) <= .14f && std::abs(Cue.Roll) < .14f);
			assert(std::abs(Cue.Turn) < .16f && std::abs(Cue.Lean) < .11f && std::abs(Cue.Shift) < .1f);
			assert(Stroke(Cue, Seated, false, false).Weight == 0.f);
			Cue.bHandsFree = true;
			Previous = Follow(Previous, Cue, 1.f/Hz);
			const auto S = Stroke(Cue, Seated, (N%3 == 1) != Cue.bAnswer, Wary && !Cue.bAnswer);
			FSample Next;
			if (S.Weight > .001f) { Next = {1+static_cast<int>(S.Take), S.Time, S.Weight, S.Hands, S.Lift, S.Sweep}; }
			Transition(Next,Last,1.f/Hz);
			assert(std::abs(Next.Weight - Last.Weight)*Hz <= 2.651f);
			if (Next.Clip != Last.Clip || Next.Hands != Last.Hands) { assert(Last.Weight <= .001f); }
			if (Next.Weight > .001f)
			{
				assert(FitsPosture(Next.Hands,Seated) && Next.Lift > 0.f && Next.Lift <= .31f);
				assert(Next.Sweep == 0.f || (!Seated && Next.Hands == EHands::Right && Next.Clip == 3));
				constexpr float End[] = {0.f,10.8f,7.23f,13.9f,18.9f};
				assert(Next.Time > 0.f && Next.Time < End[Next.Clip]);
				if (Next.Hands == EHands::Right) { assert(LeftArm(Next.Hands,Next.Weight) == 0.f); }
			}
			Last = Next;
		}
		assert(Last.Weight == 0.f);
	}
}

int main(int argc, char** argv)
{
	using namespace SpaceSpeech;
	Turns();
	CloseSpeakingFrame();
	FieldConversation();
	ReplyHands();
	ReplayDuringStroke();
	FTrack track;
	assert(PoseSize(0u) == 0 && PoseSize(0x314f5653u) == 3 && PoseSize(0x324f5653u) == 8);
	unsigned char sample[8] = {0, 0, 0, 255, 191, 128, 63, 255};
	auto a = FViseme::Read(sample);
	assert(a.Timed && a.Spread == 1.f && a.Tip > a.Dental && a.Dental > a.Bite);
	assert(a.Salience(0.f) == 0.f && a.Salience(.55f) > .55f);
	assert(!FViseme::Between(a, {}, .5f).Timed);
	FViseme b{};
	b.Timed = true;
	assert(FViseme::Between(a, b, -.1f).Spread == 1.f);
	assert(FViseme::Between(a, b, .5f).Spread == .5f);
	assert(FViseme::Between(a, b, 1.1f).Spread == 0.f);
	track.Build(600, 1.f / 60.f, 1u, [](int){ return 0.f; });
	assert(track.Count == 0 && track.Sample(1.f).HandStrength == 0.f);
	track.Build(6, 0.f, 1u, [](int){ assert(false); return 1.f; });
	assert(track.Count == 0 && track.Duration == 0.f);
	int total = 0, hands = 0, later = 0, longLines = 0, breaths = 0, stressed = 0;
	for (int i = 1; i < argc; ++i)
	{
		std::ifstream bank(argv[i], std::ios::binary);
		assert(bank);
		std::vector<unsigned char> data((std::istreambuf_iterator<char>(bank)), {});
		auto word = [&](size_t offset)
		{
			std::uint32_t value = 0;
			assert(offset + 4 <= data.size());
			std::memcpy(&value, &data[offset], 4);
			return value;
		};
		const int stride = PoseSize(word(0));
		assert(stride == 3 || stride == 8);
		int tip = 0, dental = 0, bite = 0, spread = 0, accent = 0;
		for (unsigned item = 0; item < word(4); ++item)
		{
			const size_t chunk = word(12 + 12*item);
			const int frames = static_cast<int>(word(chunk + 4));
			const float duration = word(chunk) / 24000.f;
			if (stride == 8)
			{
				unsigned char peaks[8] = {};
				for (int j = 0; j < frames; ++j)
				{
					const size_t offset = chunk + 8 + stride*j;
					for (int k = 0; k < stride; ++k)
					{
						const auto v = data.at(offset+k);
						if (j == 0 || j == frames-1) { assert(v == 0); }
						if (data.at(offset+2) >= 171 && k != 2 && k != 7) { assert(v == 0); }
						peaks[k] = std::max(peaks[k], v);
					}
				}
				spread += peaks[3] > 110;
				tip += peaks[4] > 110;
				dental += peaks[5] > 110;
				bite += peaks[6] > 100;
				accent += peaks[7] > 105;
			}
			track.Build(frames, duration / (frames - 1), word(8 + 12*item), [&](int j)
			{
				assert(j >= 0 && j < frames);
				const size_t offset = chunk + 8 + stride*j;
				const float jaw = data.at(offset) / 255.f;
				return stride == 8 ? FViseme::Read(&data[offset]).Salience(jaw) : jaw;
			});
			++total;
			ReplyMotion(track,total);
			stressed += track.Count > 0;
			bool gestured = false, second = false, glanced = false;
			FCue prev;
			for (int j = -1; j < frames + 60; ++j)
			{
				const float time = j * duration / (frames - 1);
				const auto cue = track.Sample(time);
				assert(std::fabs(cue.Yaw) <= .04f && std::fabs(cue.Pitch) <= .08f);
				assert(std::fabs(cue.Roll) <= .05f && std::fabs(cue.Glance) <= 1.f);
				assert(cue.HandStrength >= 0.f && cue.HandStrength < .81f);
				assert(std::fabs(prev.HandStrength - cue.HandStrength) < .067f);
				assert(std::fabs(prev.Pitch - cue.Pitch) < .015f);
				if (time >= duration + .32f)
				{
					assert(cue.Brow == 0.f && cue.Pitch == 0.f && cue.HandStrength == 0.f);
				}
				gestured |= cue.HandStrength > .25f;
				glanced |= std::fabs(cue.Glance) > .35f;
				second |= cue.HandStrength > .25f && cue.bAnswer;
				prev = cue;
			}
			hands += gestured;
			breaths += glanced;
			if (duration >= 5.f)
			{
				++longLines;
				later += second;
			}
		}
		if (stride == 8)
		{
			const int n = static_cast<int>(word(4));
			std::printf("Speech %d, spread %d, tip %d, dental %d, bite %d, accent %d of %d\n",
				i, spread, tip, dental, bite, accent, n);
			assert(spread > n*.82f && tip > n*.8f && dental > n*.15f && bite > n*.18f && accent > n*.96f);
		}
	}
	std::printf("Stress on %d/%d lines, gestures on %d, glances on %d, second gesture on %d/%d longer lines\n",
		stressed, total, hands, breaths, later, longLines);
	std::fflush(stdout);
	assert(total >= 1200 && stressed > total * .95f && hands > total * .47f && hands < total * .93f);
	assert(later > longLines * .70f && breaths > 10);
}
