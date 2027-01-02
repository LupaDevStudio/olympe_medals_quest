/** Scrolling of the tree of the sports by the guides. */

type ShowSport = (sportId: string) => void;
let showSport: ShowSport | null = null;

export function setSportsTree(show: ShowSport): () => void {
  showSport = show;
  return () => { showSport = null; };
}

export const showSportInTree = (sportId: string) => showSport?.(sportId);
