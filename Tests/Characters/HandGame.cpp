#include "SpaceHandGame.h"
#include <initializer_list>

#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>

using namespace SpaceHandGame;

namespace
{
	int Leaves=0, Throws=0;
	void PlayEveryBranch(const FMatch& Offered,int Hz)
	{
		assert(Offered.Phase==EPhase::Choose && !Offered.Decided());
		const auto Before=Offered.Theirs;
		for (int Choice=0;Choice<3;++Choice)
		{
			auto Game=Offered;
			assert(!Game.Choose(-1) && !Game.Choose(3));
			assert(!Game.Action(false).Active);
			assert(Game.Choose(Choice) && Game.Theirs==Before);
			assert(Game.Action(false).Left==Offered.Left);
			assert(Game.Action(true).Left==Offered.Left);
			++Throws;
			const auto Result=Compare(ESign(Choice),Before);
			assert(int(Result)==-int(Compare(Before,ESign(Choice))));
			assert(Game.Advance(-1.)==FMatch::EEvent::None);
			assert(Game.Advance(std::numeric_limits<double>::quiet_NaN())==FMatch::EEvent::None);
			assert(Game.Elapsed==0.);
			int Calls=0,Ready=0,Shows=0;
			double Last=0.;
			for (int Frame=0; Game.Phase==EPhase::Count; ++Frame)
			{
				assert(Frame<4*Hz+3);
				const auto Event=Game.Advance(Frame==8 ? 1.1 : 1./Hz);
				if (Event==FMatch::EEvent::Ready) { ++Ready; break; }
				assert(!Game.Choose(Choice));
				const auto My=Game.Action(true),Their=Game.Action(false);
				assert(My.Active && Their.Active && My.Pilot && !Their.Pilot);
				assert(My.Seconds==Their.Seconds && My.Sign==ESign(Choice) && Their.Sign==Before);
				assert(My.Weight()>=0. && My.Weight()<=1. && Their.Frame()>=0. && Their.Frame()<=1.);
				assert(My.Height()>=-1.e-5 && My.Height()<=1.061);
				assert(My.WristLevel()>=0. && My.WristLevel()<.24);
				assert(Their.Inset()==.068 && Their.WristLevel()>=-.291 && Their.WristLevel()<.09);
				if (My.Seconds>1.746 && My.Seconds<2.45)
				{
					auto Low=My; Low.LowGlove=true;
					assert(My.WristLevel()-Low.WristLevel()>.138);
					assert(Low.Inset()-My.Inset()>.181);
				}
				assert(My.Reveal()>=Last-1.e-5 && My.Reveal()<=1.);
				Last=My.Reveal();
				if (My.Seconds<1.372) { assert(My.Reveal()==0. && Their.Reveal()==0.); }
				if (Game.Elapsed<SettleAt) { assert(!Game.Scored && Game.Rounds==Offered.Rounds); }
				if (Event==FMatch::EEvent::Result)
				{
					assert(++Calls==1 && My.Reveal()==1. && Their.Reveal()==1.);
					assert(My.Weight()==1. && Their.Frame()==1.);
				}
				if (My.Reveal()==1. && Their.Frame()>.98) { ++Shows; }
			}
			assert(Calls==1 && Ready==1 && Shows>=Hz*.47);
			assert(Game.Rounds==Offered.Rounds+1 && Game.Rounds<=FMatch::RoundLimit);
			assert(Game.Pilot==Offered.Pilot+(Result==EResult::Pilot));
			assert(Game.Resident==Offered.Resident+(Result==EResult::Visitor));
			assert(!Game.Action(true).Active && !Game.Action(false).Active);
			if (!Game.Decided()) { PlayEveryBranch(Game,Hz); continue; }
			++Leaves;
			const bool Ask=Game.Pilot>=Game.Resident;
			assert(Game.Phase==(Ask?EPhase::Ask:EPhase::Answer));
			assert(!Game.Choose(1));
			FMemory Life;
			assert(!Life.Valid());
			assert(!Life.Remember(Game,-1,3) && !Life.Remember(Game,Ask?2:3,3));
			for (int I=0; I<(Ask?2:3); ++I)
			{
				assert(Life.Remember(Game,I,3));
				assert(Life.Valid() && !Life.Told && Life.Day==3 && Life.Topic==(Ask?I:I+2));
				assert(Life.Played==I+1 && Life.Wins==(Game.Pilot>Game.Resident?I+1:0));
				Life.Told=true;
				assert(!Life.Remember(Game,I,2) && Life.Told);
			}
			Life.Topic=5;
			assert(!Life.Valid());
		}
	}
}

int main()
{
	static_assert(Compare(ESign::Scissors,ESign::Paper)==EResult::Pilot);
	static_assert(Compare(ESign::Rock,ESign::Scissors)==EResult::Pilot);
	static_assert(Compare(ESign::Paper,ESign::Rock)==EResult::Pilot);
	FMatch Match;
	FMemory Life;
	assert(!Life.Remember(Match,0,1) && !Match.Active());
	for (int H=0;H<5;++H)
	{
		const int Rates[]={20,24,30,60,120};
		for (unsigned Seed=0;Seed<29;++Seed)
		{
			for (bool Left : {false,true})
			{
				Match.Begin(Seed*5381u,Left);
				assert(Match.Left==Left);
				PlayEveryBranch(Match,Rates[H]);
			}
		}
	}
	std::printf("%d completed conversations, %d throws\n",Leaves,Throws);
}
