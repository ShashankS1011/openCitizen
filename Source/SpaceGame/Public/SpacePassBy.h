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
		double Wide = 0.;        // what the two of them carry past their shoulders
	};

	/** How far behind others one likes to walk, middle to middle: 1.2 to 2.5 m, each person their own. */
	inline double LikesApart(std::uint32_t Id) { return 120.+130.*double((Id*2654435761u)>>16&1023)/1023.; }

	/**
	 * What of their pace somebody keeps who has others just before them on the same way: half a dozen people sent down one arcade went as a knot,
	 * shoulder to shoulder. Whoever is clearly faster goes by instead. Near without those they are out with.
	 */
	inline double Follows(std::uint32_t Id, double Speed, const FNear* Near, int Count, bool bLaden = false)
	{
		double Keeps = 1.;
		// (With a load in their arms two metres and more: they cannot see their feet, and a row of porters is a row and not a heap.)
		const double Own = bLaden ? 205.+LikesApart(Id)*.5 : LikesApart(Id), Beside = bLaden ? 150. : 105.;
		for (int I = 0; I < Count; ++I)
		{
			const FNear& N = Near[I];
			if (N.More > 0. || N.VX < 35. || std::abs(N.VY) > .6*N.VX || std::abs(N.Y) > Beside || Speed > (bLaden ? 2.1 : 1.3)*N.VX) { continue; } // (one before them who drops back for a third is not slow)
			if (N.X > 25. && N.X < Own) { Keeps = std::min(Keeps, (N.VX/Speed)*(.62+.38*(N.X-25.)/(Own-25.))); }
			// (Side by side and strangers: one of them drops back.)
			else if (std::abs(N.X) <= 25. && (N.X > 4. || (N.X > -4. && Id > N.Id))) { Keeps = std::min(Keeps, .7*N.VX/Speed); }
		}
		return std::clamp(Keeps, .55, 1.);
	}

	/**
	 * How far short of the way they go the body turns, radians, for a way that leans off by Slant. Round somebody the feet go aside and the chest stays
	 * on where they are going: two thirds of a small lean, never more than 16 degrees. With the body turned all the way every time, a street swung its
	 * shoulders to and fro seven times a minute.
	 */
	inline double KeepsAhead(double Slant)
	{
		constexpr double Most = 16./57.29578;
		return Most*std::tanh(.67*Slant/Most);
	}

	/** Somebody who stands: ahead and to the right of whoever comes, and whom they talk with (0 nobody). */
	struct FStander { double X = 0., Y = 0.; std::uint32_t Talk = 0; };

	/**
	 * A knot of people across the way is seen from afar and gone round as one thing, behind the backs of those at its end: whoever only ever looked for room between the
	 * next two ended up in the midst of five who talked, with a crate. Ahead: how far the way goes straight on. Gives how many points lead round (0: nothing in the way,
	 * or too long a way round), nearest first. Side: -1 or 1 to look at that side only, 0 the shorter one; Went: the side it is.
	 */
	inline int RoundKnot(const FStander* All, int Count, double Ahead, double Wide, double Side, double (&Out)[2][2], double& Went)
	{
		constexpr int Most = 24;
		constexpr double Berth = 106., Farthest = 470.;
		Count = std::min(Count, Most);
		const auto Tied = [&](int A, int B)
		{
			const double Far = std::hypot(All[A].X-All[B].X, All[A].Y-All[B].Y);
			return Far < (All[A].Talk && All[A].Talk == All[B].Talk ? 260. : 150.+Wide);
		};
		// Where the way goes between two of them, or right at one who talks with others.
		bool In[Most] = {}; int Open[Most], Has = 0;
		for (int A = 0; A < Count; ++A) { for (int B = 0; B < A; ++B)
		{
			if ((All[A].Y < 0.) == (All[B].Y < 0.) || !Tied(A, B)) { continue; }
			const double X = All[A].X-All[A].Y*(All[B].X-All[A].X)/(All[B].Y-All[A].Y);
			if (X < 150. || X > std::min(Ahead, 900.)) { continue; }
			for (const int I : {A, B}) { if (!In[I]) { In[I] = true; Open[Has++] = I; } }
		} }
		for (int I = 0; I < Count; ++I) { if (!In[I] && All[I].Talk && std::abs(All[I].Y) < 50.+.5*Wide && All[I].X > 150. && All[I].X < std::min(Ahead, 900.)) { In[I] = true; Open[Has++] = I; } }
		if (!Has) { return 0; }
		for (int K = 0; K < Has; ++K) { for (int I = 0; I < Count; ++I) { if (!In[I] && All[I].X > 60. && Tied(Open[K], I)) { In[I] = true; Open[Has++] = I; } } }
		double Low[2] = {1.e9, 1.e9}, High[2] = {-1.e9, -1.e9};
		for (int K = 0; K < Has; ++K) { const double V[] = {All[Open[K]].X, All[Open[K]].Y}; for (int D = 0; D < 2; ++D) { Low[D] = std::min(Low[D], V[D]); High[D] = std::max(High[D], V[D]); } }
		// (Whoever goes to somebody in it, or to something behind their backs, has to go there.)
		if (Low[0] < 110. || High[0]+110. > Ahead) { return 0; }
		const double Edge[2] = {Low[1]-Berth-Wide, High[1]+Berth+Wide};
		const bool bDeep = High[0]-Low[0] >= 90.;
		double Best = 1.e9;
		for (int S = 0; S < 2; ++S)
		{
			// (A few steps aside, not a walk of its own.)
			const double Y = Edge[S];
			if ((Side != 0. && (Side > 0.) != (S == 1)) || std::abs(Y) > std::min(Farthest, .9*Low[0]+60.) || std::abs(Y) >= Best) { continue; }
			const double X0 = bDeep ? Low[0] : .5*(Low[0]+High[0]), X1 = bDeep ? High[0] : X0;
			// (And not out of one knot into the next.)
			bool bFree = true;
			for (int I = 0; I < Count && bFree; ++I)
			{
				if (In[I]) { continue; }
				const double T = std::clamp((All[I].X*X0+All[I].Y*Y)/(X0*X0+Y*Y), 0., 1.), Off = std::min(std::hypot(All[I].X-X0*T, All[I].Y-Y*T), std::hypot(All[I].X-std::clamp(All[I].X, X0, X1), All[I].Y-Y));
				bFree = Off > 74.+.5*Wide || All[I].X < 60.;
			}
			if (!bFree) { continue; }
			Best = std::abs(Y); Went = S ? 1. : -1.;
			Out[0][0] = X0; Out[1][0] = X1; Out[0][1] = Out[1][1] = Y;
		}
		return Best > 1.e8 ? 0 : bDeep ? 2 : 1;
	}

	/** Between two who stand and talk, when there is no way round: how far ahead their line is crossed and how much too narrow it is. False if they are not crossed at all. */
	inline bool Crosses(const FStander& A, const FStander& B, double Wide, double& Ahead, double& Lacks)
	{
		if ((A.Y < 0.) == (B.Y < 0.)) { return false; }
		const double Far = std::hypot(A.X-B.X, A.Y-B.Y);
		Ahead = A.X-A.Y*(B.X-A.X)/(B.Y-A.Y); Lacks = 142.+Wide-Far;
		return Far < 260. && Ahead > 0.;
	}

	/** Before a gap that is being made for them: what they may go at most, to stand still three quarters of a metre from it. */
	inline double WaitsAt(double Ahead) { return std::sqrt(2.*150.*std::max(Ahead-72., 0.)); }

	class FPass
	{
	public:
		static constexpr double Room = 84.; // middle to middle: 60 from the one's middle to the other's shoulder
		static constexpr double Sees = 620.;

		double Slant = 0.;    // off their way, radians, to the right
		double Slow = 1.;     // of their pace
		double Shoulder = 0.; // drawn back: -1 the left, 1 the right
		double Lacks = 0.;    // what there is too little of to get by, centimetres
		std::uint32_t Tight = 0; // the first whom they would brush against (over 34 cm short), and by how much
		double Short = 0.;
		bool bEased = true;   // begins sooner and swings over; before, the way broke into straight pieces and the whole body turned left, right and left between three people who stood there

		bool bEarly = true;   // sees them five seconds ahead and takes all of that time to go over; before, 3.4 s, and was over half a second too soon: the way bent by up to 38 degrees
		bool bLooks = false;  // slows a little at first, as one does who has just seen somebody
		double Till = 1.e9;   // as far as their way goes straight on: whoever stands behind the next corner is nobody to go round
		std::uint32_t Whom = 0; // the one they go round just now; 0 nobody

		/** Open(Side): how far there is room to that side; asked only where there is somebody to go round, three times a second. */
		template <class FOpen>
		void Step(double Dt, double Speed, const FNear* Near, int Count, FOpen&& Open)
		{
			Dt = std::clamp(Dt, 0., .2);
			// When each of them is nearest, and how far to which side they are then, if all go on as they do.
			struct FMeet { double T, Y, Room; std::uint32_t Id; };
			FMeet Meet[Most];
			int Met = 0;
			double Soonest = 9., Far = Sees;
			Whom = 0;
			for (int I = 0; I < Count && Met < Most; ++I)
			{
				const FNear& N = Near[I];
				if (N.X < -20. || N.X > (!bEased ? 340. : bEarly ? std::min(Sees, Till) : 430.) || std::abs(N.Y) > 260.) { continue; }
				const double RX = Speed-N.VX, RY = -N.VY, Sq = RX*RX+RY*RY, Closing = N.X*RX+N.Y*RY;
				// (Beside them already, or going the same way at the same pace: nothing to go round.)
				if (Closing <= 0. || Sq < 25.*25. || Closing > (bEarly ? 5. : 3.4)*Sq) { continue; }
				const double T = Closing/Sq, MX = N.X-RX*T, MY = N.Y-RY*T;
				// (Two whose ways cross: the one goes on before or behind the other. What counts is how near they come, to the side they come from.)
				const double Off = std::sqrt(MX*MX+MY*MY), Y = std::abs(MX) > std::abs(MY) ? (MY >= 0. ? Off : -Off) : MY;
				Meet[Met++] = {T, Y, Room+N.More+N.Wide, N.Id};
				if (Off < Room+N.More+N.Wide+(Busy_ ? 6. : 0.) && T < Soonest) { Soonest = T; Far = std::hypot(N.X, N.Y); Whom = N.Id; }
			}
			const bool bAny = Soonest < 9.;
			Lacks = 0.; Tight = 0; Short = 0.;
			double Goal = 0., Pace = 1., Draw = 0.;
			if (bAny)
			{
				Since = Busy_ ? Since+Dt : 0.;
				if (!Busy_ || (Asked += Dt) > .33) { Asked = 0.; Free[0] = Open(-1.); Free[1] = Open(1.); }
				// How far over they go: the least that leaves everybody their room. What was decided holds until something is clearly better.
				double Best = 1.e9, Over = 0., Worst = 0.;
				for (int K = -Steps; K <= Steps; ++K)
				{
					const double D = K*Grain;
					if (D > Free[1]+1. || -D > Free[0]+1.) { continue; }
					double Cost = std::abs(D)*.010+(D < 0. ? .06 : 0.), Lack = 0., First = 9., Gap = 0.; std::uint32_t By = 0; // (straight at one another both keep to the right)
					if (Busy_) { Cost += std::min(std::abs(D-Plan), 90.)*.012+(D*Plan < 0. ? .5 : 0.); }
					for (int I = 0; I < Met; ++I)
					{
						const double Got = std::clamp(D, -Brisk*Speed*Meet[I].T-8., Brisk*Speed*Meet[I].T+8.);
						const double Want = Meet[I].Room, Miss = std::max(0., Want-std::abs(Meet[I].Y-Got));
						Cost += 9.*(Miss/Want)*(Miss/Want)*(1.25-.25*Meet[I].T)+(Miss > Want-50. ? 2.5 : 0.);
						// (Through somebody to the other side of them.)
						if (Meet[I].Y*D > 0. && std::abs(D) > std::abs(Meet[I].Y) && Meet[I].T < .45) { Cost += 3.; }
						const double Less = Miss-(Want-Room); Lack = std::max(Lack, Less); // (what is missing of the extra room slows nobody down)
						if (Less > 34. && Meet[I].T < First) { First = Meet[I].T; Gap = Less; By = Meet[I].Id; } // (not the tightest: that one may stand five metres on)
					}
					if (Cost < Best) { Best = Cost; Over = D; Worst = Lack; Tight = By; Short = Gap; }
				}
				Plan = Over; Busy_ = true; Gone = 0.; Lacks = Worst;
				const double Across = std::min(Brisk*Speed, std::abs(Over)/(bEased ? std::max(Soonest-(bEarly ? 0. : .6), .6) : std::max(Soonest-.25, .30)));
				Goal = (Over < 0. ? -1. : 1.)*std::asin(std::clamp(Across/std::max(Speed, 30.), 0., Brisk));
				// Not enough room for that: slower the nearer they are, and the shoulder on their side goes back.
				const double Tight = std::clamp((Worst-8.)/42., 0., 1.), Close = std::clamp((190.-Far)/110., 0., 1.);
				Pace = 1.-.48*Tight*Close; if (bLooks && Since < .8 && Soonest > .9) { Pace = std::min(Pace, .86); } Draw = (Over < 0. ? 1. : -1.)*Tight*Close;
			}
			else if (Busy_ && (Gone += Dt) > .35) { Busy_ = false; Plan = 0.; }
			// (Into it as one leans into a bend; out of it a little later than the other has gone by.)
			const auto To = [Dt](double& V, double G, double Rate) { V += std::clamp(G-V, -Rate*Dt, Rate*Dt); };
			const double Was = Slant;
			if (bEased) { Swing(Goal, Dt); }
			else { To(Slant, Goal, bAny ? 1.7 : .8); }
			To(Slow, Pace, 1.4);
			To(Shoulder, Draw, 2.6);
			Plan -= std::sin(.5*(Was+Slant))*Speed*Slow*Dt;
		}

		bool Busy() const { return Busy_ || std::abs(Slant) > .01 || Slow < .99 || std::abs(Shoulder) > .01; }

	private:
		/** As a spring that does not swing past, and with a moment's thought before it: what they aim at may change from one look to the next. */
		void Swing(double Goal, double Dt)
		{
			constexpr double Rate = 7., Thought = .2;
			Aims += (Goal-Aims)*(1.-std::exp(-Dt/Thought));
			const double Gap = Slant-Aims, C = Turning+Gap*Rate, E = std::exp(-Rate*Dt);
			Slant = Aims+(Gap+C*Dt)*E;
			Turning = (Turning-C*Rate*Dt)*E;
		}

		static constexpr int Most = 12, Steps = 21;
		static constexpr double Grain = 10., Brisk = .62;
		double Plan = 0., Free[2] = {}, Asked = 0., Gone = 9., Since = 0., Aims = 0., Turning = 0.;
		bool Busy_ = false;
	};

	/**
	 * Two or three who talk stand so that each has the others before them. Once they have made room for somebody they may stand in a row, and the one
	 * in the middle has their back to a friend. Gives false as long as it is well; else where each goes, with as little walking as possible.
	 */
	inline bool Ring(const double (*At)[2], int Count, double Apart, double (*To)[2])
	{
		if (Count < 2 || Count > 3) { return false; }
		bool bWell = true;
		double Mid[2] = {};
		for (int I = 0; I < Count; ++I)
		{
			Mid[0] += At[I][0]/Count; Mid[1] += At[I][1]/Count;
			const double* A = At[(I+1)%Count];
			const double* B = At[(I+2)%Count];
			const double AX = A[0]-At[I][0], AY = A[1]-At[I][1], BX = B[0]-At[I][0], BY = B[1]-At[I][1];
			const double Far = std::hypot(AX, AY);
			bWell &= Far > .68*Apart && Far < 1.6*Apart;
			if (Count == 3) { bWell &= AX*BX+AY*BY > -.34*Far*std::hypot(BX, BY); } // 110 degrees from the one to the other
		}
		if (bWell) { return false; }
		const double Radius = Count == 2 ? .5*Apart : .5774*Apart, Turn = 6.283185307/Count;
		double Best = 1.e18;
		for (int Way = 0; Way < Count-1; ++Way)
		{
			for (int K = 0; K < 72; ++K)
			{
				// (All the way round: which of them stands first matters.)
				for (int S = 0; S < Count; ++S)
				{
					double Here = 0.;
					for (int I = 0; I < Count; ++I)
					{
						const double A = (K+72.*S)*Turn/72.+I*(Way ? -Turn : Turn);
						Here += std::pow(Mid[0]+Radius*std::cos(A)-At[I][0], 2.)+std::pow(Mid[1]+Radius*std::sin(A)-At[I][1], 2.);
					}
					if (Here < Best)
					{
						Best = Here;
						for (int I = 0; I < Count; ++I)
						{
							const double A = (K+72.*S)*Turn/72.+I*(Way ? -Turn : Turn);
							To[I][0] = Mid[0]+Radius*std::cos(A); To[I][1] = Mid[1]+Radius*std::sin(A);
						}
					}
				}
			}
		}
		return true;
	}
}
