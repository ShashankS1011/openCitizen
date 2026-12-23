#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

/**
 * How somebody on their way goes by other people: seen from three metres off, on one side and to the end on that side, with a hand's
 * breadth between the shoulders; and where there is no room for that, slower and with one shoulder drawn back.
 * X is ahead along their own way, Y to the right. Centimetres and seconds. Nothing here knows the engine.
 */
namespace SpacePassBy
{
	struct FNear
	{
		std::uint32_t Id = 0;
		double X = 0., Y = 0.;   // from them to the other
		double VX = 0., VY = 0.; // how the other goes
		double More = 0.;        // room on top of what anybody gets
	};

	/** How far behind others one likes to walk, middle to middle: 1.2 to 2.5 m, each person their own. */
	inline double LikesApart(std::uint32_t Id) { return 120.+130.*double((Id*2654435761u)>>16&1023)/1023.; }

	/**
	 * What of their pace somebody keeps who has others just before them on the same way: half a dozen people sent down one arcade went as a knot,
	 * shoulder to shoulder. Whoever is clearly faster goes by instead. Near without those they are out with.
	 */
	inline double Follows(std::uint32_t Id, double Speed, const FNear* Near, int Count)
	{
		double Keeps = 1.;
		const double Own = LikesApart(Id);
		for (int I = 0; I < Count; ++I)
		{
			const FNear& N = Near[I];
			if (N.More > 0. || N.VX < 35. || std::abs(N.VY) > .6*N.VX || std::abs(N.Y) > 105. || Speed > 1.3*N.VX) { continue; }
			if (N.X > 25. && N.X < Own) { Keeps = std::min(Keeps, (N.VX/Speed)*(.62+.38*(N.X-25.)/(Own-25.))); }
			// (Side by side and strangers: one of them drops back.)
			else if (std::abs(N.X) <= 25. && (N.X > 4. || (N.X > -4. && Id > N.Id))) { Keeps = std::min(Keeps, .7*N.VX/Speed); }
		}
		return std::clamp(Keeps, .55, 1.);
	}

	class FPass
	{
	public:
		static constexpr double Room = 84.; // middle to middle: 60 from the one's middle to the other's shoulder
		static constexpr double Sees = 340.;

		double Slant = 0.;    // off their way, radians, to the right
		double Slow = 1.;     // of their pace
		double Shoulder = 0.; // drawn back: -1 the left, 1 the right

		/** Open(Side): how far there is room to that side; asked only where there is somebody to go round, three times a second. */
		template <class FOpen>
		void Step(double Dt, double Speed, const FNear* Near, int Count, FOpen&& Open)
		{
			Dt = std::clamp(Dt, 0., .2);
			// When each of them is nearest, and how far to which side they are then, if all go on as they do.
			struct FMeet { double T, Y, Room; };
			FMeet Meet[Most];
			int Met = 0;
			double Soonest = 9., Far = Sees;
			for (int I = 0; I < Count && Met < Most; ++I)
			{
				const FNear& N = Near[I];
				if (N.X < -20. || N.X > Sees || std::abs(N.Y) > 260.) { continue; }
				const double RX = Speed-N.VX, RY = -N.VY, Sq = RX*RX+RY*RY, Closing = N.X*RX+N.Y*RY;
				// (Beside them already, or going the same way at the same pace: nothing to go round.)
				if (Closing <= 0. || Sq < 25.*25. || Closing > 3.4*Sq) { continue; }
				const double T = Closing/Sq, MX = N.X-RX*T, MY = N.Y-RY*T;
				// (Two whose ways cross: the one goes on before or behind the other. What counts is how near they come, to the side they come from.)
				const double Off = std::sqrt(MX*MX+MY*MY), Y = std::abs(MX) > std::abs(MY) ? (MY >= 0. ? Off : -Off) : MY;
				Meet[Met++] = {T, Y, Room+N.More};
				if (Off < Room+N.More+(Busy_ ? 6. : 0.) && T < Soonest) { Soonest = T; Far = std::hypot(N.X, N.Y); }
			}
			const bool bAny = Soonest < 9.;
			double Goal = 0., Pace = 1., Draw = 0.;
			if (bAny)
			{
				if (!Busy_ || (Asked += Dt) > .33) { Asked = 0.; Free[0] = Open(-1.); Free[1] = Open(1.); }
				// How far over they go: the least that leaves everybody their room. What was decided holds until something is clearly better.
				double Best = 1.e9, Over = 0., Short = 0.;
				for (int K = -Steps; K <= Steps; ++K)
				{
					const double D = K*Grain;
					if (D > Free[1]+1. || -D > Free[0]+1.) { continue; }
					double Cost = std::abs(D)*.010+(D < 0. ? .06 : 0.), Lack = 0.; // (straight at one another both keep to the right)
					if (Busy_) { Cost += std::min(std::abs(D-Plan), 90.)*.012+(D*Plan < 0. ? .5 : 0.); }
					for (int I = 0; I < Met; ++I)
					{
						const double Got = std::clamp(D, -Brisk*Speed*Meet[I].T-8., Brisk*Speed*Meet[I].T+8.);
						const double Want = Meet[I].Room, Miss = std::max(0., Want-std::abs(Meet[I].Y-Got));
						Cost += 9.*(Miss/Want)*(Miss/Want)*(1.25-.25*Meet[I].T)+(Miss > Want-50. ? 2.5 : 0.);
						// (Through somebody to the other side of them.)
						if (Meet[I].Y*D > 0. && std::abs(D) > std::abs(Meet[I].Y) && Meet[I].T < .45) { Cost += 3.; }
						Lack = std::max(Lack, Miss-(Want-Room)); // (what is missing of the extra room slows nobody down)
					}
					if (Cost < Best) { Best = Cost; Over = D; Short = Lack; }
				}
				Plan = Over; Busy_ = true; Gone = 0.;
				const double Across = std::min(Brisk*Speed, std::abs(Over)/std::max(Soonest-.25, .30));
				Goal = (Over < 0. ? -1. : 1.)*std::asin(std::clamp(Across/std::max(Speed, 30.), 0., Brisk));
				// Not enough room for that: slower the nearer they are, and the shoulder on their side goes back.
				const double Tight = std::clamp((Short-8.)/42., 0., 1.), Close = std::clamp((190.-Far)/110., 0., 1.);
				Pace = 1.-.48*Tight*Close; Draw = (Over < 0. ? 1. : -1.)*Tight*Close;
			}
			else if (Busy_ && (Gone += Dt) > .35) { Busy_ = false; Plan = 0.; }
			// (Into it as one leans into a bend; out of it a little later than the other has gone by.)
			const auto To = [Dt](double& V, double G, double Rate) { V += std::clamp(G-V, -Rate*Dt, Rate*Dt); };
			const double Was = Slant;
			To(Slant, Goal, bAny ? 1.7 : .8);
			To(Slow, Pace, 1.4);
			To(Shoulder, Draw, 2.6);
			Plan -= std::sin(.5*(Was+Slant))*Speed*Slow*Dt;
		}

		bool Busy() const { return Busy_ || std::abs(Slant) > .01 || Slow < .99 || std::abs(Shoulder) > .01; }

	private:
		static constexpr int Most = 12, Steps = 21;
		static constexpr double Grain = 10., Brisk = .62;
		double Plan = 0., Free[2] = {}, Asked = 0., Gone = 9.;
		bool Busy_ = false;
	};
}
