import React from 'react';

export interface PetFaceOption {
  id: string;
  label: string;
  species: string;
}

export const PET_FACE_OPTIONS: PetFaceOption[] = [
  { id: 'owl', label: 'Owl', species: 'Wise Owl' },
  { id: 'raccoon', label: 'Raccoon', species: 'Banker Raccoon' },
  { id: 'fox', label: 'Fox', species: 'Cheeky Fox' },
  { id: 'cat', label: 'Cat', species: 'Cyber Cat' },
  { id: 'parrot', label: 'Parrot', species: 'Polyglot Parrot' },
  { id: 'shiba', label: 'Shiba', species: 'Shiba Pup' },
  { id: 'husky', label: 'Husky', species: 'Sentinel Husky' },
  { id: 'llama', label: 'Alpaca', species: 'Fiscal Alpaca' },
  { id: 'hamster', label: 'Hamster', species: 'DJ Hamster' },
  { id: 'bear', label: 'Bear', species: 'Captain Bear' },
  { id: 'bunny', label: 'Bunny', species: 'Fluffy Bunny' },
];

const AVATAR_ALIAS_MAP: Record<string, string> = {
  owl: 'owl',
  'trending-up': 'raccoon',
  raccoon: 'raccoon',
  target: 'fox',
  fox: 'fox',
  code: 'cat',
  cat: 'cat',
  languages: 'parrot',
  parrot: 'parrot',
  briefcase: 'shiba',
  shiba: 'shiba',
  dog: 'shiba',
  shield: 'husky',
  husky: 'husky',
  wolf: 'husky',
  receipt: 'llama',
  llama: 'llama',
  alpaca: 'llama',
  cpu: 'hamster',
  hamster: 'hamster',
  compass: 'bear',
  bear: 'bear',
  book: 'bunny',
  bunny: 'bunny',
  rabbit: 'bunny',
  paw: 'bunny',
};

export function resolvePetFaceKey(avatar?: string): string {
  const key = (avatar || '').trim().toLowerCase();
  return AVATAR_ALIAS_MAP[key] || 'bunny';
}

interface PetFaceIconProps {
  avatar?: string;
  className?: string;
}

export const PetFaceIcon: React.FC<PetFaceIconProps> = ({ avatar, className = 'w-8 h-8' }) => {
  const face = resolvePetFaceKey(avatar);

  return (
    <svg
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {face === 'owl' && (
        <g>
          {/* Ear tufts */}
          <path d="M13 24L10 10L24 17Z" fill="#7C3AED" />
          <path d="M51 24L54 10L40 17Z" fill="#7C3AED" />
          {/* Head */}
          <ellipse cx="32" cy="35" rx="23" ry="22" fill="#8B5CF6" />
          {/* Cute mini grad cap accent */}
          <path d="M22 14L32 9L42 14L32 18Z" fill="#312E81" stroke="#FDE047" strokeWidth="1.2" />
          <path d="M40 15V21" stroke="#FDE047" strokeWidth="1.5" strokeLinecap="round" />
          <circle cx="40" cy="22" r="1.6" fill="#FDE047" />
          {/* Facial disc */}
          <circle cx="23" cy="35" r="11" fill="#EDE9FE" />
          <circle cx="41" cy="35" r="11" fill="#EDE9FE" />
          {/* Belly feather tuft */}
          <path d="M24 51Q32 45 40 51Q32 57 24 51Z" fill="#DDD6FE" />
          {/* Big shiny eyes */}
          <circle cx="23" cy="35" r="6" fill="#1E1B4B" />
          <circle cx="41" cy="35" r="6" fill="#1E1B4B" />
          <circle cx="21" cy="32.5" r="2.2" fill="#FFFFFF" />
          <circle cx="39" cy="32.5" r="2.2" fill="#FFFFFF" />
          <circle cx="25" cy="37" r="1" fill="#FFFFFF" />
          <circle cx="43" cy="37" r="1" fill="#FFFFFF" />
          {/* Round golden glasses */}
          <circle cx="23" cy="35" r="8.5" stroke="#FBBF24" strokeWidth="1.8" />
          <circle cx="41" cy="35" r="8.5" stroke="#FBBF24" strokeWidth="1.8" />
          <path d="M31.5 35H32.5" stroke="#FBBF24" strokeWidth="1.8" />
          {/* Rosy cheeks */}
          <ellipse cx="14.5" cy="42.5" rx="3.5" ry="2" fill="#F472B6" fillOpacity="0.6" />
          <ellipse cx="49.5" cy="42.5" rx="3.5" ry="2" fill="#F472B6" fillOpacity="0.6" />
          {/* Tiny beak */}
          <path d="M29.5 40L32 44.5L34.5 40Z" fill="#F59E0B" />
        </g>
      )}

      {face === 'raccoon' && (
        <g>
          {/* Rounded ears */}
          <circle cx="15" cy="18" r="8" fill="#475569" />
          <circle cx="49" cy="18" r="8" fill="#475569" />
          <circle cx="15" cy="18" r="4.5" fill="#CBD5E1" />
          <circle cx="49" cy="18" r="4.5" fill="#CBD5E1" />
          {/* Fluffy face */}
          <ellipse cx="32" cy="35" rx="23" ry="20" fill="#94A3B8" />
          <path d="M12 37Q20 53 32 54Q44 53 52 37Q44 43 32 43Q20 43 12 37Z" fill="#E2E8F0" />
          {/* Bandit mask */}
          <ellipse cx="22.5" cy="33" rx="9" ry="6.5" transform="rotate(-10 22.5 33)" fill="#1E293B" />
          <ellipse cx="41.5" cy="33" rx="9" ry="6.5" transform="rotate(10 41.5 33)" fill="#1E293B" />
          {/* Forehead stripe */}
          <path d="M32 15V28" stroke="#334155" strokeWidth="3.2" strokeLinecap="round" />
          {/* Sparkling eyes */}
          <circle cx="22.5" cy="33" r="4" fill="#0F172A" />
          <circle cx="41.5" cy="33" r="4" fill="#0F172A" />
          <circle cx="21.2" cy="31.5" r="1.7" fill="#FFFFFF" />
          <circle cx="40.2" cy="31.5" r="1.7" fill="#FFFFFF" />
          {/* Snout & nose */}
          <ellipse cx="32" cy="42" rx="7" ry="5" fill="#F8FAFC" />
          <ellipse cx="32" cy="40" rx="3.2" ry="2.2" fill="#0F172A" />
          <path d="M29 44Q32 46.8 35 44" stroke="#334155" strokeWidth="1.6" strokeLinecap="round" />
          {/* Blush */}
          <ellipse cx="15" cy="41.5" rx="3.5" ry="2" fill="#FB7185" fillOpacity="0.55" />
          <ellipse cx="49" cy="41.5" rx="3.5" ry="2" fill="#FB7185" fillOpacity="0.55" />
          {/* Cute emerald CFO bowtie */}
          <path d="M25 53L32 56L25 59Z" fill="#10B981" />
          <path d="M39 53L32 56L39 59Z" fill="#10B981" />
          <circle cx="32" cy="56" r="2.2" fill="#34D399" />
        </g>
      )}

      {face === 'fox' && (
        <g>
          {/* Big pointed fox ears */}
          <path d="M12 29L11 9L28 19Z" fill="#F97316" />
          <path d="M52 29L53 9L36 19Z" fill="#F97316" />
          <path d="M14.5 25L14 13.5L24 19.5Z" fill="#FFF7ED" />
          <path d="M49.5 25L50 13.5L40 19.5Z" fill="#FFF7ED" />
          {/* Cheeky fox head */}
          <path d="M10 34C10 21 20 15 32 15C44 15 54 21 54 34C54 46 43 54 32 54C21 54 10 46 10 34Z" fill="#FB923C" />
          {/* Cream lower cheeks */}
          <path d="M10.5 36C15 35 23 39 32 42C41 39 49 35 53.5 36C52 47 42 54 32 54C22 54 12 47 10.5 36Z" fill="#FFF7ED" />
          {/* Eyes */}
          <circle cx="22.5" cy="32.5" r="4.3" fill="#1E1B4B" />
          <circle cx="41.5" cy="32.5" r="4.3" fill="#1E1B4B" />
          <circle cx="21" cy="30.8" r="1.8" fill="#FFFFFF" />
          <circle cx="40" cy="30.8" r="1.8" fill="#FFFFFF" />
          <circle cx="24" cy="34" r="0.9" fill="#FFFFFF" />
          <circle cx="43" cy="34" r="0.9" fill="#FFFFFF" />
          {/* Rosy cheeks */}
          <ellipse cx="16" cy="40" rx="3.8" ry="2.2" fill="#FB7185" fillOpacity="0.6" />
          <ellipse cx="48" cy="40" rx="3.8" ry="2.2" fill="#FB7185" fillOpacity="0.6" />
          {/* Button nose & smile */}
          <ellipse cx="32" cy="40.5" rx="3.2" ry="2.2" fill="#1E1B4B" />
          <path d="M27.5 44.5Q32 48 36.5 44.5" stroke="#7C2D12" strokeWidth="1.8" strokeLinecap="round" />
        </g>
      )}

      {face === 'cat' && (
        <g>
          {/* Pointy kitty ears */}
          <path d="M13 28L13 10L28 19Z" fill="#3B82F6" />
          <path d="M51 28L51 10L36 19Z" fill="#3B82F6" />
          <path d="M16 25L16 14.5L25 20Z" fill="#F9A8D4" />
          <path d="M48 25L48 14.5L39 20Z" fill="#F9A8D4" />
          {/* Round cat head */}
          <ellipse cx="32" cy="36" rx="22.5" ry="19.5" fill="#60A5FA" />
          {/* Forehead stripes */}
          <path d="M32 17V23M27 18L28.5 23M37 18L35.5 23" stroke="#1D4ED8" strokeWidth="2.2" strokeLinecap="round" />
          {/* Cream muzzle patch */}
          <ellipse cx="32" cy="43.5" rx="11" ry="7.5" fill="#EFF6FF" />
          {/* Shiny cat eyes */}
          <circle cx="22.5" cy="33.5" r="4.5" fill="#0F172A" />
          <circle cx="41.5" cy="33.5" r="4.5" fill="#0F172A" />
          <circle cx="21" cy="31.8" r="1.9" fill="#FFFFFF" />
          <circle cx="40" cy="31.8" r="1.9" fill="#FFFFFF" />
          <circle cx="24" cy="35" r="1" fill="#38BDF8" />
          <circle cx="43" cy="35" r="1" fill="#38BDF8" />
          {/* Sleek coder glasses */}
          <rect x="15.5" y="28" width="14" height="10.5" rx="4" stroke="#E0F2FE" strokeWidth="1.6" />
          <rect x="34.5" y="28" width="14" height="10.5" rx="4" stroke="#E0F2FE" strokeWidth="1.6" />
          <path d="M29.5 33H34.5" stroke="#E0F2FE" strokeWidth="1.6" />
          {/* Whiskers */}
          <path d="M8 38L16 39.5M8 43L16 42.5M56 38L48 39.5M56 43L48 42.5" stroke="#BFDBFE" strokeWidth="1.6" strokeLinecap="round" />
          {/* Pink triangle nose & :3 mouth */}
          <path d="M29.5 40.5H34.5L32 43.2Z" fill="#F472B6" />
          <path d="M27.5 45Q29.8 47.5 32 45Q34.2 47.5 36.5 45" stroke="#1E3A8A" strokeWidth="1.6" strokeLinecap="round" />
          {/* Blush */}
          <ellipse cx="16.5" cy="42" rx="3.2" ry="1.8" fill="#F472B6" fillOpacity="0.6" />
          <ellipse cx="47.5" cy="42" rx="3.2" ry="1.8" fill="#F472B6" fillOpacity="0.6" />
        </g>
      )}

      {face === 'parrot' && (
        <g>
          {/* Cheerful feather crest */}
          <path d="M28 16C25 8 31 6 33 13C35 7 42 9 37 17Z" fill="#FACC15" />
          <path d="M24 18C20 12 24 10 28 16Z" fill="#2DD4BF" />
          {/* Round parrot head */}
          <circle cx="32" cy="36" r="21" fill="#14B8A6" />
          {/* White cheek masks */}
          <ellipse cx="21.5" cy="34" rx="8.5" ry="7.5" fill="#F0FDFA" />
          <ellipse cx="42.5" cy="34" rx="8.5" ry="7.5" fill="#F0FDFA" />
          {/* Bright eyes */}
          <circle cx="22" cy="33" r="4.2" fill="#0F172A" />
          <circle cx="42" cy="33" r="4.2" fill="#0F172A" />
          <circle cx="20.6" cy="31.5" r="1.7" fill="#FFFFFF" />
          <circle cx="40.6" cy="31.5" r="1.7" fill="#FFFFFF" />
          {/* Rosy cheeks */}
          <ellipse cx="16" cy="41" rx="3.8" ry="2.2" fill="#FB7185" fillOpacity="0.65" />
          <ellipse cx="48" cy="41" rx="3.8" ry="2.2" fill="#FB7185" fillOpacity="0.65" />
          {/* Cute curved golden beak */}
          <path d="M26 37C26 33 38 33 38 37C38 43 34 48 32 48C30 48 26 43 26 37Z" fill="#F59E0B" />
          <path d="M28 42Q32 45 36 42" stroke="#B45309" strokeWidth="1.6" strokeLinecap="round" />
        </g>
      )}

      {face === 'shiba' && (
        <g>
          {/* Perked Shiba ears */}
          <path d="M13 28L13 11L27 19Z" fill="#D97706" />
          <path d="M51 28L51 11L37 19Z" fill="#D97706" />
          <path d="M16 25L16 15L24 20Z" fill="#FEF3C7" />
          <path d="M48 25L48 15L40 20Z" fill="#FEF3C7" />
          {/* Chubby Shiba face */}
          <ellipse cx="32" cy="36" rx="23" ry="20" fill="#F59E0B" />
          {/* Cream Shiba urajiro face mask */}
          <path d="M11 39C14 33 22 35 26 38C28 34 36 34 38 38C42 35 50 33 53 39C52 49 43 56 32 56C21 56 12 49 11 39Z" fill="#FFFBEB" />
          {/* Signature Shiba oval eyebrows */}
          <ellipse cx="23" cy="26.5" rx="3.2" ry="1.8" fill="#FFFBEB" />
          <ellipse cx="41" cy="26.5" rx="3.2" ry="1.8" fill="#FFFBEB" />
          {/* Sparkling puppy eyes */}
          <circle cx="22.5" cy="33.5" r="4.1" fill="#1C1917" />
          <circle cx="41.5" cy="33.5" r="4.1" fill="#1C1917" />
          <circle cx="21.2" cy="32" r="1.7" fill="#FFFFFF" />
          <circle cx="40.2" cy="32" r="1.7" fill="#FFFFFF" />
          {/* Rosy cheeks */}
          <ellipse cx="15.5" cy="41.5" rx="3.6" ry="2" fill="#FB7185" fillOpacity="0.6" />
          <ellipse cx="48.5" cy="41.5" rx="3.6" ry="2" fill="#FB7185" fillOpacity="0.6" />
          {/* Nose & happy smile */}
          <ellipse cx="32" cy="40" rx="3.5" ry="2.4" fill="#1C1917" />
          <path d="M27.5 44.5Q30 47.5 32 45Q34 47.5 36.5 44.5" stroke="#451A03" strokeWidth="1.7" strokeLinecap="round" />
          <ellipse cx="32" cy="48.2" rx="2.5" ry="2.2" fill="#FB7185" />
        </g>
      )}

      {face === 'husky' && (
        <g>
          {/* Alert husky ears */}
          <path d="M13 28L12 10L27 19Z" fill="#334155" />
          <path d="M51 28L52 10L37 19Z" fill="#334155" />
          <path d="M16 25L15.5 14.5L24.5 20Z" fill="#BAE6FD" />
          <path d="M48 25L48.5 14.5L39.5 20Z" fill="#BAE6FD" />
          {/* Head */}
          <ellipse cx="32" cy="36" rx="22.5" ry="19.5" fill="#475569" />
          {/* Husky white face mask */}
          <path d="M12 37C12 29 19 25 25 28C28 24 36 24 39 28C45 25 52 29 52 37C52 48 43 55 32 55C21 55 12 48 12 37Z" fill="#F1F5F9" />
          {/* Cute cyan shield mark on forehead */}
          <path d="M32 19L35 21.5L34 25.5L32 27L30 25.5L29 21.5Z" fill="#22D3EE" />
          {/* Icy blue sparkling eyes */}
          <circle cx="22.5" cy="34" r="4.4" fill="#0891B2" />
          <circle cx="41.5" cy="34" r="4.4" fill="#0891B2" />
          <circle cx="22.5" cy="34" r="2.5" fill="#0F172A" />
          <circle cx="41.5" cy="34" r="2.5" fill="#0F172A" />
          <circle cx="21" cy="32.2" r="1.6" fill="#FFFFFF" />
          <circle cx="40" cy="32.2" r="1.6" fill="#FFFFFF" />
          {/* Blush */}
          <ellipse cx="16" cy="41.5" rx="3.4" ry="1.9" fill="#F472B6" fillOpacity="0.5" />
          <ellipse cx="48" cy="41.5" rx="3.4" ry="1.9" fill="#F472B6" fillOpacity="0.5" />
          {/* Nose & smile */}
          <ellipse cx="32" cy="41" rx="3.3" ry="2.2" fill="#0F172A" />
          <path d="M28 45Q32 48 36 45" stroke="#1E293B" strokeWidth="1.7" strokeLinecap="round" />
        </g>
      )}

      {face === 'llama' && (
        <g>
          {/* Tall rounded alpaca ears */}
          <ellipse cx="20" cy="14" rx="5.5" ry="11" transform="rotate(-12 20 14)" fill="#FDE68A" />
          <ellipse cx="44" cy="14" rx="5.5" ry="11" transform="rotate(12 44 14)" fill="#FDE68A" />
          <ellipse cx="20" cy="14" rx="2.7" ry="6.5" transform="rotate(-12 20 14)" fill="#FBCFE8" />
          <ellipse cx="44" cy="14" rx="2.7" ry="6.5" transform="rotate(12 44 14)" fill="#FBCFE8" />
          {/* Fluffy alpaca wool cloud head */}
          <circle cx="21" cy="24" r="8" fill="#FEF3C7" />
          <circle cx="32" cy="20" r="9" fill="#FEF3C7" />
          <circle cx="43" cy="24" r="8" fill="#FEF3C7" />
          <ellipse cx="32" cy="37" rx="20.5" ry="18.5" fill="#FEF3C7" />
          {/* Face oval */}
          <ellipse cx="32" cy="39" rx="16.5" ry="14" fill="#FFFBEB" />
          {/* Cute dark eyes */}
          <circle cx="23.5" cy="35.5" r="3.8" fill="#1C1917" />
          <circle cx="40.5" cy="35.5" r="3.8" fill="#1C1917" />
          <circle cx="22.3" cy="34.2" r="1.5" fill="#FFFFFF" />
          <circle cx="39.3" cy="34.2" r="1.5" fill="#FFFFFF" />
          {/* Tiny fiscal spectacles */}
          <circle cx="23.5" cy="35.5" r="6.3" stroke="#10B981" strokeWidth="1.5" />
          <circle cx="40.5" cy="35.5" r="6.3" stroke="#10B981" strokeWidth="1.5" />
          <path d="M29.8 35.5H34.2" stroke="#10B981" strokeWidth="1.5" />
          {/* Blush */}
          <ellipse cx="17.5" cy="42.5" rx="3.4" ry="2" fill="#FB7185" fillOpacity="0.6" />
          <ellipse cx="46.5" cy="42.5" rx="3.4" ry="2" fill="#FB7185" fillOpacity="0.6" />
          {/* Sweet alpaca Y-nose */}
          <path d="M29.5 41.5L32 43.5L34.5 41.5M32 43.5V46.5M28.5 47Q32 49.5 35.5 47" stroke="#78350F" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
        </g>
      )}

      {face === 'hamster' && (
        <g>
          {/* Mini DJ headphone band */}
          <path d="M11 32C11 16 20 9 32 9C44 9 53 16 53 32" stroke="#06B6D4" strokeWidth="3.5" strokeLinecap="round" />
          {/* Round hamster ears */}
          <circle cx="16" cy="20" r="6.5" fill="#FDBA74" />
          <circle cx="48" cy="20" r="6.5" fill="#FDBA74" />
          <circle cx="16" cy="20" r="3.5" fill="#FBCFE8" />
          <circle cx="48" cy="20" r="3.5" fill="#FBCFE8" />
          {/* Headphone ear cups */}
          <rect x="6.5" y="27" width="6" height="13" rx="3" fill="#22D3EE" />
          <rect x="51.5" y="27" width="6" height="13" rx="3" fill="#22D3EE" />
          {/* Super chubby cheeks */}
          <ellipse cx="32" cy="37" rx="22" ry="19" fill="#FED7AA" />
          <ellipse cx="32" cy="42" rx="18" ry="13" fill="#FFF7ED" />
          {/* Cute eyes */}
          <circle cx="22.5" cy="33" r="4.3" fill="#1C1917" />
          <circle cx="41.5" cy="33" r="4.3" fill="#1C1917" />
          <circle cx="21" cy="31.3" r="1.8" fill="#FFFFFF" />
          <circle cx="40" cy="31.3" r="1.8" fill="#FFFFFF" />
          {/* Big rosy hamster cheeks */}
          <ellipse cx="15.5" cy="40.5" rx="4.5" ry="2.8" fill="#FB7185" fillOpacity="0.65" />
          <ellipse cx="48.5" cy="40.5" rx="4.5" ry="2.8" fill="#FB7185" fillOpacity="0.65" />
          {/* Tiny pink nose & cute bucktooth smile */}
          <ellipse cx="32" cy="39" rx="2.4" ry="1.8" fill="#F43F5E" />
          <path d="M27.5 43Q30 45.8 32 43.2Q34 45.8 36.5 43" stroke="#7C2D12" strokeWidth="1.6" strokeLinecap="round" />
        </g>
      )}

      {face === 'bear' && (
        <g>
          {/* Round bear ears */}
          <circle cx="15" cy="18" r="8" fill="#B45309" />
          <circle cx="49" cy="18" r="8" fill="#B45309" />
          <circle cx="15" cy="18" r="4.3" fill="#FDE68A" />
          <circle cx="49" cy="18" r="4.3" fill="#FDE68A" />
          {/* Warm bear face */}
          <ellipse cx="32" cy="36" rx="22.5" ry="20" fill="#D97706" />
          {/* Little captain star badge */}
          <circle cx="32" cy="21" r="4.2" fill="#0284C7" stroke="#BAE6FD" strokeWidth="1.2" />
          <circle cx="32" cy="21" r="1.5" fill="#FDE047" />
          {/* Cream bear muzzle */}
          <ellipse cx="32" cy="43" rx="11.5" ry="8.5" fill="#FEF3C7" />
          {/* Friendly eyes */}
          <circle cx="22.5" cy="33" r="4.1" fill="#1C1917" />
          <circle cx="41.5" cy="33" r="4.1" fill="#1C1917" />
          <circle cx="21.2" cy="31.5" r="1.7" fill="#FFFFFF" />
          <circle cx="40.2" cy="31.5" r="1.7" fill="#FFFFFF" />
          {/* Blush */}
          <ellipse cx="15.5" cy="40.5" rx="3.6" ry="2.1" fill="#FB7185" fillOpacity="0.6" />
          <ellipse cx="48.5" cy="40.5" rx="3.6" ry="2.1" fill="#FB7185" fillOpacity="0.6" />
          {/* Bear nose & smile */}
          <ellipse cx="32" cy="40.5" rx="4" ry="2.7" fill="#451A03" />
          <path d="M27.5 45.5Q32 49 36.5 45.5" stroke="#451A03" strokeWidth="1.7" strokeLinecap="round" />
        </g>
      )}

      {face === 'bunny' && (
        <g>
          {/* Tall cute bunny ears (right one slightly tilted) */}
          <ellipse cx="22" cy="15" rx="5.5" ry="12.5" transform="rotate(-8 22 15)" fill="#E9D5FF" />
          <ellipse cx="42" cy="15.5" rx="5.5" ry="12.5" transform="rotate(14 42 15.5)" fill="#E9D5FF" />
          <ellipse cx="22" cy="15.5" rx="2.7" ry="8" transform="rotate(-8 22 15.5)" fill="#F9A8D4" />
          <ellipse cx="42" cy="16" rx="2.7" ry="8" transform="rotate(14 42 16)" fill="#F9A8D4" />
          {/* Soft bunny head */}
          <ellipse cx="32" cy="39" rx="21.5" ry="18" fill="#F3E8FF" />
          {/* Sparkling eyes */}
          <circle cx="23" cy="36.5" r="4.2" fill="#1E1B4B" />
          <circle cx="41" cy="36.5" r="4.2" fill="#1E1B4B" />
          <circle cx="21.6" cy="35" r="1.7" fill="#FFFFFF" />
          <circle cx="39.6" cy="35" r="1.7" fill="#FFFFFF" />
          {/* Rosy cheeks */}
          <ellipse cx="16" cy="43" rx="3.8" ry="2.2" fill="#F472B6" fillOpacity="0.65" />
          <ellipse cx="48" cy="43" rx="3.8" ry="2.2" fill="#F472B6" fillOpacity="0.65" />
          {/* Pink nose & sweet smile */}
          <ellipse cx="32" cy="41.5" rx="2.6" ry="1.8" fill="#F472B6" />
          <path d="M27.5 45.5Q29.8 48 32 45.5Q34.2 48 36.5 45.5" stroke="#581C87" strokeWidth="1.6" strokeLinecap="round" />
        </g>
      )}
    </svg>
  );
};
