/** Yearly competitions: favourite, chances and ranking. */
import { ACTIVITIES, CompetitionActivity } from './activities';
import { Athlete } from './athlete';
import {
  COUNTRIES_STRENGTH, COUNTRY_ENEMY, COUNTRY_NAME, MAX_LEVEL_RIVALS_COMPETITION, NUMBER_RIVALS,
  RANDOM_PERFORMANCE_DEVIATION, RATIO_FAVOURITE, REPUTATION_COMPETITION, REPUTATION_LOST_DEFEAT,
} from './constants';
import { FIRST_NAMES, NAMES } from './data';
import type { Game } from './game';
import { getNormalQuantile, maxBy, range, round } from './math';
import { choose, random, randomInteger, sample, shuffle } from './random';
import type { CompetitionResult, Favourite, Gender } from './types';
import { TEXT } from '../i18n/text';

/** Number of trimesters during which the same athlete is the favourite. */
const CAREER_FAVOURITE: [number, number] = [12, 24];
/** Many favourites come from the main enemies of Elysia. */
const PROBABILITY_ENEMY = 0.4;
/** Number of performances considered to compute the chances. */
const NUMBER_QUANTILES = 41;
/** Only for the portraits. */
const AGE_RIVALS = 25;
/** Points given for a performance of 1. */
const MAX_POINTS = 1000;
/** Number of athletes displayed during the animation of the results. */
const NUMBER_DISPLAYED = 6;

const GENDERS: Gender[] = ['male', 'female'];

/** Get the favourite of a competition, who changes after several years. */
export function getFavourite(game: Game, activity: CompetitionActivity): Favourite {
  const competition = game.getCompetition(activity.id);
  if (competition.favourite === undefined || competition.favourite.end_date <= game.date) {
    let country = COUNTRY_NAME;
    if (activity.type !== 'national') {
      country = random() < PROBABILITY_ENEMY
        ? COUNTRY_ENEMY : choose(Object.keys(COUNTRIES_STRENGTH));
    }
    const gender = choose(GENDERS);
    competition.favourite = {
      name: `${choose(FIRST_NAMES[country][gender])} ${choose(NAMES[country])}`,
      country,
      end_date: game.date + randomInteger(...CAREER_FAVOURITE),
    };
  }
  return competition.favourite;
}

function getProbabilityToBeat(performance: number, minimum: number, maximum: number): number {
  if (performance >= Math.min(maximum, MAX_LEVEL_RIVALS_COMPETITION)) {
    return 1;
  }
  return Math.max(performance - minimum, 0) / (maximum - minimum);
}

/** Compute the probabilities to be on the podium, and to win. */
export function estimateCompetition(
  game: Game, activity: CompetitionActivity, athlete: Athlete,
): { podium: number; victory: number } {
  const [minimum, maximum] = activity.getRivalsLevels(game);
  const average = athlete.computePerformance(activity.sportId, false);
  const deviation = RANDOM_PERFORMANCE_DEVIATION * athlete.getTraitFactor('deviation');
  const numberOthers = NUMBER_RIVALS - 1;
  let podium = 0;
  let victory = 0;
  for (const index of range(NUMBER_QUANTILES)) {
    const performance =
      average * getNormalQuantile((index + 0.5) / NUMBER_QUANTILES, 1, deviation);
    const beatRival = getProbabilityToBeat(performance, minimum, maximum);
    const beatFavourite = getProbabilityToBeat(performance, maximum, maximum * RATIO_FAVOURITE);
    // Probabilities to have 0, 1 or 2 of the other rivals ahead
    const ahead = [
      beatRival ** numberOthers,
      numberOthers * (1 - beatRival) * beatRival ** (numberOthers - 1),
      ((numberOthers * (numberOthers - 1)) / 2) *
        (1 - beatRival) ** 2 * beatRival ** (numberOthers - 2),
    ];
    victory += beatFavourite * ahead[0];
    podium += ahead[0] + ahead[1] + beatFavourite * ahead[2];
  }
  return { podium: podium / NUMBER_QUANTILES, victory: victory / NUMBER_QUANTILES };
}

/** Describe a competition before the registration of an athlete. */
export function getCompetitionText(game: Game, activityId: string, athlete: Athlete): string {
  const activity = ACTIVITIES[activityId] as CompetitionActivity;
  const favourite = getFavourite(game, activity);
  const { podium, victory } = estimateCompetition(game, activity, athlete);
  const texts = TEXT.data.competitions;
  const lines = [
    texts.chances.replace('[PODIUM]', String(round(100 * podium)))
      .replace('[VICTORY]', String(round(100 * victory))),
    texts.favourite.replace('[NAME]', favourite.name)
      .replace('[COUNTRY]', TEXT.data.countries[favourite.country]),
  ];
  const titleFactor = game.getTitleFactor(activityId);
  if (titleFactor > 1) {
    lines.push(texts.title.replace('@', String(round(100 * (titleFactor - 1)))));
  }
  if (game.unlockedModes.includes('reputation')) {
    lines.push(texts.reputation
      .replace('@', TEXT.formatFollowers(
        REPUTATION_COMPETITION[activity.type][activity.sportCategory]))
      .replace('€', TEXT.formatFollowers(REPUTATION_LOST_DEFEAT)));
  }
  return lines.join('\n');
}

/** Create a rival only to display the name and the portrait, always the same for one name. */
function createRival(country: string, fullName?: [string, string]): Athlete {
  const names = FIRST_NAMES[country];
  let gender: Gender;
  let firstName: string;
  let name: string;
  if (fullName === undefined) {
    gender = choose(GENDERS);
    firstName = choose(names[gender]);
    name = choose(NAMES[country]);
  } else {
    [firstName, name] = fullName;
    gender = names.female.includes(firstName) ? 'female' : 'male';
  }
  return new Athlete({
    id: `rival_${firstName}_${name}`,
    first_name: firstName,
    name,
    gender,
    nationality: country,
    age: AGE_RIVALS,
    trait: '',
  });
}

export type Competitor = { athlete: Athlete; points: number; position: number };

/** Create the ranking of a finished competition, `null` if the athlete has left the team. */
export function getCompetitionRanking(game: Game, result: CompetitionResult): Competitor[] | null {
  const ourAthlete = game.team.find(athlete => athlete.id === result.athlete_id);
  if (ourAthlete === undefined) {
    return null;
  }
  const activity = ACTIVITIES[result.activity_id] as CompetitionActivity;
  const { favourite } = game.getCompetition(activity.id);
  // Only one athlete from each country, except in the national competitions
  const countries = activity.type === 'national'
    ? result.rivals.map(() => COUNTRY_NAME)
    : sample(
      Object.keys(COUNTRIES_STRENGTH).filter(id => id !== favourite?.country),
      result.rivals.length);
  const rivals = countries.map(country => createRival(country));
  if (favourite !== undefined) {
    const firstName = maxBy(
      Object.values(FIRST_NAMES[favourite.country]).flat().filter(
        text => favourite.name.startsWith(`${text} `)),
      text => text.length)!;
    rivals[rivals.length - 1] = createRival(
      favourite.country, [firstName, favourite.name.slice(firstName.length + 1)]);
  }

  // Our athlete is before the rivals with the same performance
  const competitors = [
    { athlete: ourAthlete, performance: result.performance },
    ...rivals.map((athlete, index) => ({ athlete, performance: result.rivals[index] })),
  ].sort((first, second) => second.performance - first.performance);
  let previousPoints = Infinity;
  return competitors.map(({ athlete, performance }, index) => {
    // The rounding must not create a tie
    const points = Math.min(round(MAX_POINTS * performance), previousPoints - 1);
    previousPoints = Math.max(points, 0);
    return { athlete, points: previousPoints, position: index + 1 };
  });
}

/** Choose the athletes of the animation, in a random order: the best rivals and ours. */
export function getDisplayedRanking(ranking: Competitor[], athleteId: string): Competitor[] {
  const isOurs = ({ athlete }: Competitor) => athlete.id === athleteId;
  return shuffle([
    ...ranking.filter(competitor => !isOurs(competitor)).slice(0, NUMBER_DISPLAYED - 1),
    ranking.find(isOurs)!,
  ]);
}
