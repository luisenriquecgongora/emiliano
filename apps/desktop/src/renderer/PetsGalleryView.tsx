import React, { useMemo, useState } from 'react';
import {
  CheckCircle2,
  Cpu,
  Layers,
  MessageSquare,
  PawPrint,
  Plug,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Wrench,
  X,
} from 'lucide-react';
import { petsApi, type ModelChoice, type PetItem } from './chats';
import { PET_FACE_OPTIONS, PetFaceIcon } from './PetFaceIcon';

const PET_CATEGORIES = [
  { id: 'all', label: 'All Pets' },
  { id: 'research', label: 'Research & Thesis' },
  { id: 'business', label: 'Business & Fiscal' },
  { id: 'growth', label: 'Growth & Outreach' },
  { id: 'coding', label: 'Coding & Maker' },
  { id: 'ops', label: 'Infra & PM' },
  { id: 'career', label: 'Career' },
  { id: 'custom', label: 'Custom' },
] as const;

const ACCENT_STYLES: Record<string, { badge: string; ring: string; chip: string }> = {
  violet: {
    badge: 'bg-violet-500/15 text-violet-300 border-violet-500/40',
    ring: 'border-violet-500/60 ring-1 ring-violet-500/30',
    chip: 'bg-violet-950/70 text-violet-200 border-violet-700/60',
  },
  emerald: {
    badge: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
    ring: 'border-emerald-500/60 ring-1 ring-emerald-500/30',
    chip: 'bg-emerald-950/70 text-emerald-200 border-emerald-700/60',
  },
  rose: {
    badge: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
    ring: 'border-rose-500/60 ring-1 ring-rose-500/30',
    chip: 'bg-rose-950/70 text-rose-200 border-rose-700/60',
  },
  blue: {
    badge: 'bg-blue-500/15 text-blue-300 border-blue-500/40',
    ring: 'border-blue-500/60 ring-1 ring-blue-500/30',
    chip: 'bg-blue-950/70 text-blue-200 border-blue-700/60',
  },
  teal: {
    badge: 'bg-teal-500/15 text-teal-300 border-teal-500/40',
    ring: 'border-teal-500/60 ring-1 ring-teal-500/30',
    chip: 'bg-teal-950/70 text-teal-200 border-teal-700/60',
  },
  sky: {
    badge: 'bg-sky-500/15 text-sky-300 border-sky-500/40',
    ring: 'border-sky-500/60 ring-1 ring-sky-500/30',
    chip: 'bg-sky-950/70 text-sky-200 border-sky-700/60',
  },
  cyan: {
    badge: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40',
    ring: 'border-cyan-500/60 ring-1 ring-cyan-500/30',
    chip: 'bg-cyan-950/70 text-cyan-200 border-cyan-700/60',
  },
};

export function renderPetAvatar(avatar: string, className = 'w-8 h-8') {
  return <PetFaceIcon avatar={avatar} className={className} />;
}

interface PetsGalleryViewProps {
  pets: PetItem[];
  loading: boolean;
  activePetId: string | null;
  onRefresh: () => void;
  onStartChat: (pet: PetItem, starterPrompt?: string, preferredModel?: ModelChoice) => void;
  onApprovePet: (petId: string) => void;
  onOpenModels: () => void;
  onBackToChats: () => void;
}

export default function PetsGalleryView({
  pets,
  loading,
  activePetId,
  onRefresh,
  onStartChat,
  onApprovePet,
  onOpenModels,
  onBackToChats,
}: PetsGalleryViewProps) {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState<string>('all');
  const [inspectedId, setInspectedId] = useState<string | null>(null);
  const [inspectorTab, setInspectorTab] = useState<'overview' | 'skills' | 'mcps' | 'models'>('overview');
  const [probing, setProbing] = useState(false);
  const [probeResults, setProbeResults] = useState<
    { id: string; ok?: boolean; status: string; tools?: number; error?: string }[] | null
  >(null);
  const [showCreate, setShowCreate] = useState(false);
  const [createName, setCreateName] = useState('');
  const [createAvatar, setCreateAvatar] = useState('bunny');
  const [createTagline, setCreateTagline] = useState('');
  const [createCategory, setCreateCategory] = useState('custom');
  const [createSkills, setCreateSkills] = useState('');
  const [createLocalModel, setCreateLocalModel] = useState('qwen3:8b');
  const [createPrompt, setCreatePrompt] = useState('');
  const [creating, setCreating] = useState(false);
  const [createErr, setCreateErr] = useState<string | null>(null);

  const handleProbeMcps = async (petId: string) => {
    setProbing(true);
    setProbeResults(null);
    try {
      const res = await petsApi.provision(petId);
      setProbeResults(res.results || []);
    } catch (e) {
      setProbeResults([{ id: petId, ok: false, status: 'error', error: String(e) }]);
    } finally {
      setProbing(false);
    }
  };

  const handleCreatePet = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!createName.trim()) return;
    setCreating(true);
    setCreateErr(null);
    try {
      const slug = createName
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-|-$/g, '') || `pet-${Date.now()}`;
      const skillList = createSkills
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      const created = await petsApi.create({
        id: slug,
        name: createName.trim(),
        short_label: createName.trim().slice(0, 20),
        tagline: createTagline.trim() || 'Custom specialist companion',
        category: createCategory,
        avatar: createAvatar,
        skills: skillList,
        system_prompt: createPrompt.trim() || `You are ${createName.trim()}, a helpful specialized companion.`,
        recommended_models: createLocalModel.trim()
          ? { local_ollama: [{ model: createLocalModel.trim(), min_vram_gb: 6, why: 'User preferred local model' }] }
          : {},
      });
      setShowCreate(false);
      setCreateName('');
      setCreateAvatar('bunny');
      setCreateTagline('');
      setCreateSkills('');
      setCreatePrompt('');
      onRefresh();
      setInspectedId(created.id);
    } catch (err) {
      setCreateErr(String(err));
    } finally {
      setCreating(false);
    }
  };

  const inspectedPet = useMemo(
    () => pets.find((p) => p.id === inspectedId) || null,
    [pets, inspectedId]
  );

  const filteredPets = useMemo(() => {
    const q = search.trim().toLowerCase();
    return pets.filter((p) => {
      if (category !== 'all' && p.category !== category) return false;
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        p.short_label.toLowerCase().includes(q) ||
        p.tagline.toLowerCase().includes(q) ||
        p.skills.some((s) => s.toLowerCase().includes(q)) ||
        p.mcp_servers.some((m) => m.id.toLowerCase().includes(q))
      );
    });
  }, [pets, search, category]);

  const readinessPill = (pet: PetItem) => {
    const st = pet.readiness?.status || 'ready';
    if (st === 'approval_required') {
      return (
        <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-full bg-amber-950/80 text-amber-300 border border-amber-700/60">
          <ShieldAlert className="w-3 h-3" />
          <span>Approval Needed</span>
        </span>
      );
    }
    if (st === 'setup_needed') {
      return (
        <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-full bg-amber-950/70 text-amber-300 border border-amber-700/60">
          <Plug className="w-3 h-3" />
          <span>Setup {pet.readiness?.missing_required_mcps} MCP</span>
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-full bg-emerald-950/70 text-emerald-300 border border-emerald-700/60">
        <CheckCircle2 className="w-3 h-3" />
        <span>Ready</span>
      </span>
    );
  };

  return (
    <div className="flex-1 flex flex-col min-h-0 h-full overflow-hidden text-slate-100 select-none">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-800/80 flex items-center justify-between gap-3 shrink-0 bg-slate-950/40">
        <div className="flex items-center space-x-2.5 min-w-0">
          <div className="p-2 rounded-xl bg-gradient-to-br from-violet-950 to-cyan-950 border border-violet-500/40 text-violet-300 shrink-0">
            <PawPrint className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-bold text-slate-100 tracking-tight truncate">Emiliano Pets</h2>
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-full bg-slate-800 text-cyan-300 border border-slate-700">
                {pets.length} companions
              </span>
            </div>
            <p className="text-[11px] text-slate-400 truncate">
              Pick a specialist companion preloaded with skills, scoped MCPs, and hardware-matched models.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            onClick={() => setShowCreate(true)}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-violet-600 hover:bg-violet-500 text-white text-[11px] font-semibold cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>New Pet</span>
          </button>
          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            title="Refresh Pets & readiness"
            className="p-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 border border-slate-700/80 cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
          <button
            type="button"
            onClick={onBackToChats}
            className="px-2.5 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-200 border border-slate-700/80 text-[11px] font-medium cursor-pointer"
          >
            Back to Chat
          </button>
        </div>
      </div>

      {/* Search & Category Filters */}
      <div className="px-4 py-2.5 border-b border-slate-800/70 flex flex-col gap-2 shrink-0 bg-slate-900/40">
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search pets by role, skill, or MCP (e.g. thesis, zotero, arxiv, plaatoos, i18n)..."
            className="w-full bg-slate-950/80 border border-slate-700/80 focus:border-cyan-500/80 rounded-xl pl-9 pr-8 py-1.5 text-xs text-slate-100 placeholder-slate-400 focus:outline-none"
          />
          {search && (
            <button
              type="button"
              onClick={() => setSearch('')}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
        <div className="flex items-center gap-1.5 overflow-x-auto pb-0.5 text-[11px]">
          {PET_CATEGORIES.map((cat) => {
            const active = category === cat.id;
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => setCategory(cat.id)}
                className={`px-2.5 py-1 rounded-lg border shrink-0 transition-colors cursor-pointer ${
                  active
                    ? 'bg-cyan-950 text-cyan-200 border-cyan-600/70 font-medium'
                    : 'bg-slate-800/60 hover:bg-slate-800 text-slate-300 border-slate-700/60'
                }`}
              >
                {cat.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Gallery + Optional Inspector Split */}
      <div className="flex-1 flex min-h-0 overflow-hidden">
        <div className="flex-1 overflow-y-auto p-4">
          {loading && pets.length === 0 ? (
            <div className="py-12 text-center text-xs text-slate-400">Loading companions...</div>
          ) : filteredPets.length === 0 ? (
            <div className="py-12 text-center text-xs text-slate-400">
              No pets match "{search}". Try clearing your filter.
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
              {filteredPets.map((pet) => {
                const style = ACCENT_STYLES[pet.accent_color] || ACCENT_STYLES.cyan;
                const isSelected = activePetId === pet.id || inspectedId === pet.id;
                const bestModel = pet.readiness?.best_model;

                return (
                  <div
                    key={pet.id}
                    onClick={() => {
                      setInspectedId(pet.id);
                      setInspectorTab('overview');
                    }}
                    className={`rounded-xl p-3.5 border transition-all cursor-pointer flex flex-col justify-between bg-slate-900/70 hover:bg-slate-800/70 ${
                      isSelected ? style.ring : 'border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-center gap-2.5 min-w-0">
                          <div className={`p-1 rounded-xl border shrink-0 ${style.badge}`}>
                            {renderPetAvatar(pet.avatar, 'w-9 h-9')}
                          </div>
                          <div className="min-w-0">
                            <div className="text-xs font-bold text-slate-100 truncate">{pet.name}</div>
                            <div className="text-[10px] text-slate-400 capitalize">{pet.category}</div>
                          </div>
                        </div>
                        {readinessPill(pet)}
                      </div>

                      <p className="text-[11px] text-slate-300 leading-relaxed mt-2.5">{pet.tagline}</p>

                      {/* Capability summary chips */}
                      <div className="flex flex-wrap gap-1.5 mt-3">
                        <span className="inline-flex items-center gap-1 text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-950/90 text-slate-300 border border-slate-800">
                          <Layers className="w-3 h-3 text-cyan-400" />
                          {pet.skills.length} skills
                        </span>
                        <span className="inline-flex items-center gap-1 text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-950/90 text-slate-300 border border-slate-800">
                          <Plug className="w-3 h-3 text-violet-400" />
                          {pet.mcp_servers.length} MCPs
                        </span>
                        {bestModel && (
                          <span className={`inline-flex items-center gap-1 text-[10px] font-mono px-1.5 py-0.5 rounded border ${style.chip}`}>
                            <Cpu className="w-3 h-3" />
                            {bestModel.model}
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="mt-3.5 pt-2.5 border-t border-slate-800/80 flex items-center justify-between gap-2">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setInspectedId(pet.id);
                          setInspectorTab('overview');
                        }}
                        className="px-2.5 py-1 rounded-lg bg-slate-800/90 hover:bg-slate-700 text-slate-300 hover:text-white text-[11px] border border-slate-700/70 cursor-pointer"
                      >
                        Inspect Stack
                      </button>
                      {pet.trust_tier === 'staged' ? (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onApprovePet(pet.id);
                          }}
                          className="px-3 py-1 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-[11px] font-semibold cursor-pointer"
                        >
                          Approve Pet
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onStartChat(pet);
                          }}
                          className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-[11px] font-semibold shadow-xs cursor-pointer"
                        >
                          <MessageSquare className="w-3 h-3" />
                          <span>Start Chat</span>
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Pet Inspector Drawer */}
        {inspectedPet && (
          <div className="w-80 xl:w-96 shrink-0 border-l border-slate-800 bg-slate-950/90 flex flex-col min-h-0 overflow-hidden">
            <div className="px-3.5 py-3 border-b border-slate-800 flex items-start justify-between gap-2 shrink-0">
              <div className="flex items-center gap-2.5 min-w-0">
                <div
                  className={`p-1 rounded-xl border shrink-0 ${
                    (ACCENT_STYLES[inspectedPet.accent_color] || ACCENT_STYLES.cyan).badge
                  }`}
                >
                  {renderPetAvatar(inspectedPet.avatar, 'w-9 h-9')}
                </div>
                <div className="min-w-0">
                  <div className="text-xs font-bold text-white truncate">{inspectedPet.name}</div>
                  <div className="text-[10px] text-slate-400 mt-0.5">{inspectedPet.tagline}</div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setInspectedId(null)}
                className="p-1 rounded text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Inspector sub-tabs */}
            <div className="flex border-b border-slate-800 px-2 pt-2 gap-1 text-[11px] shrink-0">
              {([
                ['overview', 'Starters'],
                ['skills', `Skills (${inspectedPet.skills.length})`],
                ['mcps', `MCPs (${inspectedPet.mcp_servers.length})`],
                ['models', 'Models'],
              ] as const).map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => setInspectorTab(id)}
                  className={`px-2 py-1.5 rounded-t-lg border-b-2 transition-colors cursor-pointer ${
                    inspectorTab === id
                      ? 'border-cyan-400 text-cyan-300 font-semibold'
                      : 'border-transparent text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <div className="flex-1 overflow-y-auto p-3.5 space-y-3 text-xs">
              {inspectorTab === 'overview' && (
                <>
                  {inspectedPet.trust_tier === 'staged' && (
                    <div className="p-2.5 rounded-xl bg-amber-950/60 border border-amber-700/70 text-[11px] text-amber-200 space-y-2">
                      <div className="font-semibold flex items-center gap-1.5">
                        <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
                        Quarantined Third-Party Pet
                      </div>
                      <p className="text-amber-200/80">
                        Inspect its MCP commands and tool permissions before activating.
                      </p>
                      <button
                        type="button"
                        onClick={() => onApprovePet(inspectedPet.id)}
                        className="w-full py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-white font-semibold cursor-pointer"
                      >
                        Approve &amp; Activate
                      </button>
                    </div>
                  )}

                  <div>
                    <div className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold mb-1.5">
                      Guided Starter Workflows
                    </div>
                    <div className="space-y-1.5">
                      {(inspectedPet.starters || []).map((st, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => onStartChat(inspectedPet, st.prompt)}
                          className="w-full text-left p-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 hover:border-cyan-600/60 transition-all cursor-pointer"
                        >
                          <div className="text-[11px] font-semibold text-cyan-300 flex items-center gap-1.5">
                            <Sparkles className="w-3 h-3 shrink-0" />
                            <span>{st.title}</span>
                          </div>
                          <div className="text-[10px] text-slate-400 mt-1 line-clamp-2">{st.prompt}</div>
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}

              {inspectorTab === 'skills' && (
                <div className="space-y-2">
                  {(inspectedPet.readiness?.skills || []).map((sk) => (
                    <div
                      key={sk.id}
                      className="p-2.5 rounded-xl bg-slate-900 border border-slate-800 space-y-1"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[11px] text-slate-100">{sk.title}</span>
                        <span
                          className={`text-[9px] font-mono px-1.5 py-0.5 rounded-full border ${
                            sk.status === 'active'
                              ? 'bg-emerald-950/70 text-emerald-300 border-emerald-700/60'
                              : 'bg-slate-800 text-slate-400 border-slate-700'
                          }`}
                        >
                          {sk.status}
                        </span>
                      </div>
                      <div className="text-[10px] font-mono text-slate-500">{sk.id}</div>
                      {sk.description && <p className="text-[10px] text-slate-400">{sk.description}</p>}
                    </div>
                  ))}
                </div>
              )}

              {inspectorTab === 'mcps' && (
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold">
                      Scoped MCP Servers
                    </span>
                    <button
                      type="button"
                      disabled={probing || inspectedPet.trust_tier === 'staged'}
                      onClick={() => handleProbeMcps(inspectedPet.id)}
                      className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-cyan-300 border border-slate-700 text-[10px] cursor-pointer disabled:opacity-40"
                    >
                      {probing ? 'Probing...' : 'Probe MCPs'}
                    </button>
                  </div>
                  {probeResults && (
                    <div className="p-2 rounded-xl bg-slate-900/90 border border-cyan-800/60 space-y-1 text-[10px]">
                      {probeResults.map((r) => (
                        <div key={r.id} className="flex items-center justify-between gap-2 font-mono">
                          <span className="text-slate-200">{r.id}</span>
                          <span className={r.ok ? 'text-emerald-300' : 'text-amber-300'}>
                            {r.status}
                            {r.error ? ` — ${r.error}` : ''}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                  {(inspectedPet.readiness?.mcp_servers || []).map((m) => (
                    <div
                      key={m.id}
                      className="p-2.5 rounded-xl bg-slate-900 border border-slate-800 space-y-1"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[11px] text-slate-100 font-mono">{m.id}</span>
                        <span
                          className={`text-[9px] font-mono px-1.5 py-0.5 rounded-full border ${
                            m.status === 'connected'
                              ? 'bg-emerald-950/70 text-emerald-300 border-emerald-700/60'
                              : m.status === 'installable'
                                ? 'bg-cyan-950/70 text-cyan-300 border-cyan-700/60'
                                : 'bg-amber-950/70 text-amber-300 border-amber-700/60'
                          }`}
                        >
                          {m.status}
                        </span>
                      </div>
                      {m.description && <p className="text-[10px] text-slate-400">{m.description}</p>}
                      {m.command && (
                        <div className="text-[10px] font-mono text-slate-500 bg-slate-950 px-2 py-1 rounded border border-slate-800 truncate">
                          {m.command} {(m.args || []).join(' ')}
                        </div>
                      )}
                    </div>
                  ))}

                  {inspectedPet.tools && Object.keys(inspectedPet.tools).length > 0 && (
                    <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800 space-y-1.5">
                      <div className="text-[10px] font-semibold text-slate-300 flex items-center gap-1.5">
                        <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                        Least-Privilege Tool Policy
                      </div>
                      {Array.isArray(inspectedPet.tools.allow) && (
                        <div className="text-[10px] text-slate-400">
                          <span className="text-emerald-300 font-mono">allow:</span>{' '}
                          {inspectedPet.tools.allow.join(', ')}
                        </div>
                      )}
                      {Array.isArray(inspectedPet.tools.disallow) && inspectedPet.tools.disallow.length > 0 && (
                        <div className="text-[10px] text-slate-400">
                          <span className="text-rose-300 font-mono">disallow:</span>{' '}
                          {inspectedPet.tools.disallow.join(', ')}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {inspectorTab === 'models' && (
                <div className="space-y-3">
                  <div>
                    <div className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold mb-1.5">
                      Local Ollama (Hardware Rated)
                    </div>
                    <div className="space-y-1.5">
                      {(inspectedPet.readiness?.local_models || []).map((lm) => (
                        <div
                          key={lm.model}
                          className="p-2 rounded-xl bg-slate-900 border border-slate-800 space-y-1"
                        >
                          <div className="flex items-center justify-between gap-1.5">
                            <span className="font-mono text-[11px] text-slate-100 truncate">{lm.model}</span>
                            <span
                              className={`text-[9px] font-mono px-1.5 py-0.5 rounded-full border shrink-0 ${
                                lm.fit === 'fits_gpu'
                                  ? 'bg-emerald-950/70 text-emerald-300 border-emerald-700/60'
                                  : lm.fit === 'slow'
                                    ? 'bg-amber-950/70 text-amber-300 border-amber-700/60'
                                    : 'bg-rose-950/70 text-rose-300 border-rose-700/60'
                              }`}
                            >
                              {lm.installed ? 'installed' : lm.fit}
                            </span>
                          </div>
                          {lm.why && <p className="text-[10px] text-slate-400">{lm.why}</p>}
                          {lm.installed && (
                            <button
                              type="button"
                              onClick={() =>
                                onStartChat(inspectedPet, undefined, { provider: 'ollama', model: lm.model })
                              }
                              className="mt-1 px-2 py-0.5 rounded bg-cyan-950 hover:bg-cyan-900 text-cyan-200 border border-cyan-700/60 text-[10px] cursor-pointer"
                            >
                              Start Chat with {lm.model}
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  {(inspectedPet.readiness?.cloud_models || []).length > 0 && (
                    <div>
                      <div className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold mb-1.5">
                        Cloud Frontier
                      </div>
                      <div className="space-y-1.5">
                        {(inspectedPet.readiness?.cloud_models || []).map((cm) => (
                          <div
                            key={`${cm.provider}/${cm.model}`}
                            className="p-2 rounded-xl bg-slate-900 border border-slate-800 space-y-1"
                          >
                            <div className="flex items-center justify-between gap-1.5">
                              <span className="font-mono text-[11px] text-slate-100 truncate">
                                {cm.provider}/{cm.model}
                              </span>
                              <span
                                className={`text-[9px] font-mono px-1.5 py-0.5 rounded-full border ${
                                  cm.ready
                                    ? 'bg-emerald-950/70 text-emerald-300 border-emerald-700/60'
                                    : 'bg-slate-800 text-slate-400 border-slate-700'
                                }`}
                              >
                                {cm.ready ? 'key ready' : 'no key'}
                              </span>
                            </div>
                            {cm.why && <p className="text-[10px] text-slate-400">{cm.why}</p>}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {inspectedPet.readiness?.auxiliary_roles &&
                    Object.keys(inspectedPet.readiness.auxiliary_roles).length > 0 && (
                      <div>
                        <div className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold mb-1.5 flex items-center gap-1">
                          <Wrench className="w-3 h-3 text-violet-400" />
                          <span>Specialist Auxiliary Roles (Nemotron / Ollama)</span>
                        </div>
                        <div className="space-y-1">
                          {Object.entries(inspectedPet.readiness.auxiliary_roles).map(([role, spec]) => (
                            <div
                              key={role}
                              className="p-2 rounded-lg bg-slate-900/80 border border-slate-800 text-[10px]"
                            >
                              <div className="font-mono font-semibold text-violet-300">{role}</div>
                              <div className="text-slate-400 font-mono mt-0.5 break-all">
                                {Object.entries(spec)
                                  .map(([k, v]) => `${k}: ${v}`)
                                  .join(' · ')}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                  <button
                    type="button"
                    onClick={onOpenModels}
                    className="w-full py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-cyan-300 border border-slate-700 text-[11px] font-medium cursor-pointer"
                  >
                    Open Models Manager
                  </button>
                </div>
              )}
            </div>

            <div className="p-3 border-t border-slate-800 shrink-0">
              <button
                type="button"
                disabled={inspectedPet.trust_tier === 'staged'}
                onClick={() => onStartChat(inspectedPet)}
                className="w-full py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-40 text-white text-xs font-semibold flex items-center justify-center gap-2 cursor-pointer"
              >
                <MessageSquare className="w-3.5 h-3.5" />
                <span>Start Chat with {inspectedPet.short_label}</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Custom Pet Builder Modal */}
      {showCreate && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm"
          onClick={() => setShowCreate(false)}
        >
          <form
            onSubmit={handleCreatePet}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-md rounded-2xl bg-slate-900 border border-slate-700 shadow-2xl p-4 space-y-3 text-xs"
          >
            <div className="flex items-center justify-between">
              <div className="font-bold text-sm text-white flex items-center gap-2">
                <PawPrint className="w-4 h-4 text-violet-400" />
                <span>Create Custom Pet</span>
              </div>
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="p-1 text-slate-400 hover:text-white cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            {createErr && (
              <div className="p-2 rounded-lg bg-rose-950/80 border border-rose-700 text-rose-200 text-[11px]">
                {createErr}
              </div>
            )}
            <div>
              <label className="block text-[10px] text-slate-400 mb-1">Pet Name *</label>
              <input
                required
                value={createName}
                onChange={(e) => setCreateName(e.target.value)}
                placeholder="e.g. Data Owl — SQL Analyst"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100 focus:outline-none focus:border-cyan-500"
              />
            </div>
            <div>
              <label className="block text-[10px] text-slate-400 mb-1.5">Pet Face</label>
              <div className="grid grid-cols-6 gap-1.5">
                {PET_FACE_OPTIONS.map((opt) => {
                  const selected = createAvatar === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setCreateAvatar(opt.id)}
                      title={opt.species}
                      className={`flex flex-col items-center justify-center p-1.5 rounded-xl border transition-all cursor-pointer ${
                        selected
                          ? 'bg-violet-500/20 border-violet-400 ring-1 ring-violet-400/50'
                          : 'bg-slate-950/80 border-slate-800 hover:border-slate-600'
                      }`}
                    >
                      <PetFaceIcon avatar={opt.id} className="w-7 h-7" />
                      <span className="text-[9px] text-slate-300 mt-0.5 truncate max-w-full">{opt.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-[10px] text-slate-400 mb-1">Category</label>
                <select
                  value={createCategory}
                  onChange={(e) => setCreateCategory(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-100"
                >
                  <option value="custom">Custom</option>
                  <option value="research">Research</option>
                  <option value="coding">Coding</option>
                  <option value="business">Business</option>
                  <option value="ops">Ops</option>
                </select>
              </div>
              <div>
                <label className="block text-[10px] text-slate-400 mb-1">Preferred Local Model</label>
                <input
                  value={createLocalModel}
                  onChange={(e) => setCreateLocalModel(e.target.value)}
                  placeholder="nemotron-3.5-lightning"
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100 font-mono"
                />
              </div>
            </div>
            <div>
              <label className="block text-[10px] text-slate-400 mb-1">Tagline</label>
              <input
                value={createTagline}
                onChange={(e) => setCreateTagline(e.target.value)}
                placeholder="Short summary of what this Pet does"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-[10px] text-slate-400 mb-1">Preloaded Skill IDs (comma-separated)</label>
              <input
                value={createSkills}
                onChange={(e) => setCreateSkills(e.target.value)}
                placeholder="review-change, literature-review-storm"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100 font-mono"
              />
            </div>
            <div>
              <label className="block text-[10px] text-slate-400 mb-1">Persona &amp; Grounding Instructions</label>
              <textarea
                rows={4}
                value={createPrompt}
                onChange={(e) => setCreatePrompt(e.target.value)}
                placeholder="Define the Pet's role, constraints, and preferred deliverables..."
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              />
            </div>
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={creating || !createName.trim()}
                className="px-3.5 py-1.5 rounded-lg bg-violet-600 hover:bg-violet-500 disabled:opacity-40 text-white font-semibold cursor-pointer"
              >
                {creating ? 'Saving...' : 'Save PET.md'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
