/** Effects of the character traits. */
import { Athlete } from '../src/engine/athlete';

const createAthlete = (trait: string) => new Athlete({ trait, fatigue: 0.5, injury_risk: 0.5 });

test.each([['daredevil', 1.5, 1], ['crystal', 1.5, 1.5], ['cautious', 0.5, 0.5]])(
  'the trait %s multiplies the injuries by %d and the illnesses by %d', (trait, injury, illness) => {
    const [athlete, normal] = [createAthlete(trait), createAthlete('modest')];
    expect(athlete.injuryFactor).toBe(injury);
    expect(athlete.getProbabilityInjury()).toBeCloseTo(injury * normal.getProbabilityInjury());
    expect(athlete.getProbabilityIllness()).toBeCloseTo(illness * normal.getProbabilityIllness());
  });
