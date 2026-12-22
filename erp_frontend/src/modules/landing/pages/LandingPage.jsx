import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowDown,
  ArrowRight,
  Boxes,
  BriefcaseBusiness,
  Factory,
  LockKeyhole,
  Menu,
  Network,
  Package,
  ShieldCheck,
  ShoppingCart,
  UserRound,
  Users,
  Wallet,
  Workflow,
  X,
} from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import { AppLogoLink, AppLogoMark } from "@/shared/components/Brand/AppLogo";
import { APP_TAGLINE } from "@/shared/constants/brand";

const NAV_LINKS = [
  { label: "Home", href: "#home" },
  { label: "Features", href: "#features" },
  { label: "Departments", href: "#departments" },
  { label: "AI Security", href: "#ai-security" },
  { label: "About", href: "#about" },
  { label: "Contact", href: "#contact" },
];

const DEPARTMENTS = [
  {
    name: "Sales",
    description: "Keep sales activity and customer operations organized.",
    icon: ShoppingCart,
  },
  {
    name: "Production",
    description: "Coordinate production work and operational records.",
    icon: Factory,
  },
  {
    name: "Inventory",
    description: "Track stock information and inventory workflows.",
    icon: Package,
  },
  {
    name: "Purchasing",
    description: "Bring purchasing records and supplier workflows together.",
    icon: Boxes,
  },
  {
    name: "Finance",
    description: "Support clear, structured financial operations.",
    icon: Wallet,
  },
  {
    name: "HR",
    description: "Organize people operations and employee information.",
    icon: Users,
  },
];

const AGENTS = [
  {
    name: "Coordinator Agent",
    description: "Interprets a request and coordinates the next workflow step.",
    icon: Network,
  },
  {
    name: "Inventory Agent",
    description: "Supports inventory-related requests and operations.",
    icon: Package,
  },
  {
    name: "Purchasing Agent",
    description: "Supports purchasing workflows and related records.",
    icon: ShoppingCart,
  },
  {
    name: "Finance Agent",
    description: "Supports finance workflows within approved boundaries.",
    icon: Wallet,
  },
  {
    name: "HR Agent",
    description: "Supports HR workflows within approved boundaries.",
    icon: UserRound,
  },
  {
    name: "Admin / Service Agent",
    description: "Supports authorized administration and service workflows.",
    icon: ShieldCheck,
  },
];

const SECURITY_CONTROLS = [
  {
    title: "Role-Based Access Control",
    description: "Access is organized around authenticated roles and departments.",
    icon: Users,
  },
  {
    title: "Task-Scope Verification",
    description: "Check that an action stays within the requested task scope.",
    icon: BriefcaseBusiness,
  },
  {
    title: "Delegation-Aware Authorization",
    description: "Evaluate whether delegated work is within the granted authority.",
    icon: Network,
  },
  {
    title: "Sequence-Aware Authorization",
    description: "Validate that an action is permitted at its workflow stage.",
    icon: Workflow,
  },
  {
    title: "Human Approval",
    description: "Sensitive operations can require a human decision before execution.",
    icon: UserRound,
  },
  {
    title: "Centralized Audit Logging",
    description: "Record authorization decisions and workflow actions centrally.",
    icon: Activity,
  },
];

const WORKFLOW_STEPS = [
  "User Request",
  "Coordinator Agent",
  "Authorization Controller",
  "Specialist Agent",
  "ERP Backend",
  "Audit Log",
];

function SectionHeading({ eyebrow, title, description, centered = false }) {
  return (
    <div className={`max-w-2xl space-y-3 ${centered ? "mx-auto text-center" : ""}`}>
      {eyebrow ? (
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#4E8D9C]">
          {eyebrow}
        </p>
      ) : null}
      <h2 className="text-3xl font-semibold tracking-tight text-[#123458] sm:text-4xl">
        {title}
      </h2>
      {description ? (
        <p className="text-base leading-7 text-slate-600">{description}</p>
      ) : null}
    </div>
  );
}

function LandingNavigation() {
  const [menuOpen, setMenuOpen] = useState(false);

  function closeMenu() {
    setMenuOpen(false);
  }

  return (
    <header className="sticky top-0 z-50 border-b border-white/10 bg-[#0B2342] backdrop-blur">
      <div className="mx-auto flex min-h-20 max-w-7xl items-center justify-between gap-5 px-4 sm:px-6 lg:px-8">
        <AppLogoLink to="/" size="md" className="w-40 rounded-md bg-white px-2 py-1 sm:w-48" />

        <nav aria-label="Main navigation" className="hidden items-center gap-6 lg:flex">
          {NAV_LINKS.map(({ href, label }) => (
            <a
              key={href}
              href={href}
              className="text-sm font-medium text-white/85 transition-colors hover:text-[#EDF7BD]"
            >
              {label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <Button asChild variant="ghost" className="text-white hover:bg-white/10 hover:text-white">
            <Link to="/login">Login</Link>
          </Button>
          <Button asChild className="bg-[#EDF7BD] text-[#123458] hover:bg-[#85C79A]">
            <Link to="/register">Get Started</Link>
          </Button>
        </div>

        <button
          type="button"
          className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-white/30 text-white transition-colors hover:bg-white/10 lg:hidden"
          aria-label={menuOpen ? "Close menu" : "Open menu"}
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((open) => !open)}
        >
          {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {menuOpen ? (
        <nav
          aria-label="Mobile navigation"
          className="border-t border-white/10 bg-[#0B2342] px-4 py-4 shadow-lg lg:hidden"
        >
          <div className="mx-auto flex max-w-7xl flex-col gap-1">
            {NAV_LINKS.map(({ href, label }) => (
              <a
                key={href}
                href={href}
                onClick={closeMenu}
                className="rounded-lg px-3 py-2.5 text-sm font-medium text-white/85 transition-colors hover:bg-white/10 hover:text-[#EDF7BD]"
              >
                {label}
              </a>
            ))}
            <div className="mt-3 flex gap-3 border-t border-white/10 pt-4">
              <Button asChild variant="outline" className="flex-1 border-white/30 text-white hover:bg-white/10 hover:text-white">
                <Link to="/login" onClick={closeMenu}>Login</Link>
              </Button>
              <Button asChild className="flex-1 bg-[#EDF7BD] text-[#123458] hover:bg-[#85C79A]">
                <Link to="/register" onClick={closeMenu}>Get Started</Link>
              </Button>
            </div>
          </div>
        </nav>
      ) : null}
    </header>
  );
}

function PlatformPreview() {
  return (
    <div className="relative mx-auto w-full max-w-xl">
      <div className="absolute -left-8 top-12 h-32 w-32 rounded-full bg-[#EDF7BD] blur-2xl" />
      <div className="absolute -right-4 bottom-8 h-40 w-40 rounded-full bg-[#85C79A]/40 blur-3xl" />
      <figure className="relative overflow-hidden rounded-3xl border border-white/70 bg-white p-2 shadow-[0_30px_90px_-40px_rgba(18,52,88,0.55)] sm:p-3">
        <img
          src="/nexora-hero.webp"
          alt="NEXORA ERP platform visual"
          className="block h-auto w-full rounded-2xl object-contain"
          decoding="async"
          fetchPriority="high"
        />
      </figure>
    </div>
  );
}

export function LandingPage() {
  useEffect(() => {
    const previousBehavior = document.documentElement.style.scrollBehavior;
    document.documentElement.style.scrollBehavior = "smooth";
    return () => {
      document.documentElement.style.scrollBehavior = previousBehavior;
    };
  }, []);

  return (
    <div className="min-h-screen bg-white text-slate-800">
      <LandingNavigation />

      <main>
        <section
          id="home"
          className="scroll-mt-24 overflow-hidden bg-gradient-to-b from-[#f7fafb] to-white"
        >
          <div className="mx-auto grid max-w-7xl items-center gap-14 px-4 py-20 sm:px-6 sm:py-28 lg:grid-cols-[1.02fr_0.98fr] lg:px-8">
            <div className="max-w-2xl">
              <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-[#4E8D9C]/20 bg-white px-3 py-1.5 text-xs font-semibold text-[#123458] shadow-sm">
                <span className="h-2 w-2 rounded-full bg-[#85C79A]" />
                {APP_TAGLINE}
              </div>
              <h1 className="text-4xl font-semibold leading-[1.08] tracking-tight text-[#123458] sm:text-5xl lg:text-6xl">
                Manage Smarter. Work Faster. Stay Secure.
              </h1>
              <p className="mt-6 max-w-xl text-lg leading-8 text-slate-600">
                Transform your business operations with intelligent enterprise management and permission-aware AI automation.
              </p>
              <div className="mt-9 flex flex-col gap-3 sm:flex-row">
                <Button
                  asChild
                  size="lg"
                  className="bg-[#123458] px-7 text-white shadow-lg shadow-[#123458]/15 transition-transform hover:-translate-y-0.5 hover:bg-[#0d2945]"
                >
                  <Link to="/register">
                    Get Started <ArrowRight className="ml-2 h-4 w-4" />
                  </Link>
                </Button>
                <Button
                  asChild
                  size="lg"
                  variant="outline"
                  className="border-[#123458]/20 bg-white px-7 text-[#123458] transition-colors hover:bg-[#EDF7BD]/60"
                >
                  <a href="#departments">Explore Platform</a>
                </Button>
              </div>
              <p className="mt-5 text-xs leading-5 text-slate-500">
                ERP workflows and an authorization-first AI architecture, designed to work together.
              </p>
            </div>
            <PlatformPreview />
          </div>
        </section>

        <section id="features" className="scroll-mt-24 border-y border-slate-100 bg-white">
          <div className="mx-auto grid max-w-7xl gap-5 px-4 py-14 sm:px-6 md:grid-cols-3 lg:px-8">
            {[
              {
                title: "One connected workspace",
                text: "Bring core enterprise operations into a clear, consistent experience.",
                icon: Boxes,
              },
              {
                title: "Department-aware access",
                text: "Keep workspaces relevant to the account's department and role.",
                icon: LockKeyhole,
              },
              {
                title: "Permission-aware automation",
                text: "Design AI workflows around explicit backend authorization decisions.",
                icon: Workflow,
              },
            ].map(({ title, text, icon: Icon }) => (
              <article key={title} className="flex gap-4 rounded-2xl p-4 transition-colors hover:bg-slate-50">
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#EDF7BD] text-[#123458]">
                  <Icon className="h-5 w-5" />
                </span>
                <div>
                  <h2 className="font-semibold text-[#123458]">{title}</h2>
                  <p className="mt-1 text-sm leading-6 text-slate-600">{text}</p>
                </div>
              </article>
            ))}
          </div>
        </section>

        <section id="departments" className="scroll-mt-24 bg-[#f7fafb]">
          <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8 lg:py-24">
            <SectionHeading
              eyebrow="Connected operations"
              title="A clear view across your business"
              description="Explore the NEXORA business departments, each with a focused place for its day-to-day operations."
              centered
            />
            <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {DEPARTMENTS.map(({ name, description, icon: Icon }) => (
                <article
                  id={`department-${name.toLowerCase()}`}
                  key={name}
                  className="group rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:border-[#4E8D9C]/40 hover:shadow-xl hover:shadow-[#123458]/[0.06] motion-reduce:transition-none"
                >
                  <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#EDF7BD] text-[#123458] transition-colors group-hover:bg-[#85C79A]/40">
                    <Icon className="h-5 w-5" />
                  </span>
                  <h3 className="mt-5 text-lg font-semibold text-[#123458]">{name}</h3>
                  <p className="mt-2 text-sm leading-6 text-slate-600">{description}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section id="ai-security" className="scroll-mt-24 bg-[#123458] text-white">
          <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8 lg:py-24">
            <div className="grid gap-12 lg:grid-cols-[0.85fr_1.15fr] lg:items-start">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#85C79A]">
                  AI orchestration model
                </p>
                <h2 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
                  Useful agents. Clear boundaries.
                </h2>
                <p className="mt-5 text-base leading-7 text-slate-200">
                  The proposed NEXORA architecture coordinates specialist agents through a deterministic authorization controller. The language model can interpret and plan; the backend controller decides whether an operation is permitted.
                </p>
                <p className="mt-4 text-xs leading-5 text-slate-300">
                  Architecture overview: agent orchestration and policy controls depend on the integrations deployed with the platform.
                </p>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                {AGENTS.map(({ name, description, icon: Icon }, index) => (
                  <article
                    key={name}
                    className={`rounded-2xl border p-4 transition-colors hover:bg-white/[0.08] ${
                      index === 0
                        ? "border-[#85C79A]/40 bg-white/[0.08] sm:col-span-2"
                        : "border-white/10 bg-white/[0.04]"
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#4E8D9C]/25 text-[#85C79A]">
                        <Icon className="h-5 w-5" />
                      </span>
                      <h3 className="font-semibold">{name}</h3>
                    </div>
                    <p className="mt-3 text-sm leading-6 text-slate-300">{description}</p>
                  </article>
                ))}
              </div>
            </div>

            <div className="mt-16 border-t border-white/10 pt-14">
              <SectionHeading
                eyebrow="Authorization principles"
                title="Security decisions belong in the backend"
                description="The target security model places deterministic policy checks between an AI request and any ERP operation—not inside the language model."
              />
              <div className="mt-9 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {SECURITY_CONTROLS.map(({ title, description, icon: Icon }) => (
                  <article key={title} className="rounded-xl border border-white/10 bg-white/[0.04] p-4">
                    <Icon className="h-5 w-5 text-[#85C79A]" />
                    <h3 className="mt-3 text-sm font-semibold">{title}</h3>
                    <p className="mt-1.5 text-xs leading-5 text-slate-300">{description}</p>
                  </article>
                ))}
              </div>
            </div>
          </div>
        </section>

        <section id="workflow" className="scroll-mt-24 bg-white">
          <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8 lg:py-24">
            <SectionHeading
              eyebrow="How it works"
              title="A policy check at every handoff"
              description="An illustrative request path keeps orchestration separate from authorization and ERP execution."
              centered
            />
            <div className="mt-12 grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
              {WORKFLOW_STEPS.map((step, index) => (
                <div key={step} className="flex items-center gap-3 lg:flex-col lg:items-stretch">
                  <article className="flex min-h-24 flex-1 items-center gap-3 rounded-xl border border-slate-200 bg-[#f7fafb] p-4 lg:flex-col lg:items-start">
                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#123458] text-xs font-bold text-white">
                      {index + 1}
                    </span>
                    <h3 className="text-sm font-semibold leading-5 text-[#123458]">{step}</h3>
                  </article>
                  {index < WORKFLOW_STEPS.length - 1 ? (
                    <>
                      <ArrowRight className="hidden h-4 w-4 shrink-0 text-[#4E8D9C] lg:block" />
                      <ArrowDown className="h-4 w-4 shrink-0 text-[#4E8D9C] lg:hidden" />
                    </>
                  ) : null}
                </div>
              ))}
            </div>
            <div className="mt-7 flex flex-wrap justify-center gap-3">
              <span className="rounded-full border border-[#85C79A]/60 bg-[#85C79A]/15 px-4 py-2 text-xs font-bold tracking-wide text-[#123458]">
                ALLOW
              </span>
              <span className="rounded-full border border-rose-200 bg-rose-50 px-4 py-2 text-xs font-bold tracking-wide text-rose-800">
                DENY
              </span>
              <span className="rounded-full border border-[#4E8D9C]/30 bg-[#4E8D9C]/10 px-4 py-2 text-xs font-bold tracking-wide text-[#123458]">
                REQUIRE HUMAN APPROVAL
              </span>
            </div>
          </div>
        </section>

        <section id="about" className="scroll-mt-24 bg-[#f7fafb]">
          <div className="mx-auto grid max-w-7xl gap-10 px-4 py-20 sm:px-6 lg:grid-cols-2 lg:items-center lg:px-8 lg:py-24">
            <div>
              <SectionHeading
                eyebrow="About NEXORA"
                title="Intelligent enterprise, thoughtfully connected"
                description="NEXORA brings enterprise operations together with an AI-agent orchestration model and a secure runtime authorization design."
              />
            </div>
            <div className="rounded-3xl border border-slate-200 bg-white p-7 shadow-sm sm:p-9">
              <div className="flex items-center gap-4">
                <AppLogoMark className="h-12 w-12" />
                <div>
                  <p className="font-semibold text-[#123458]">NEXORA</p>
                  <p className="text-sm text-slate-500">{APP_TAGLINE}</p>
                </div>
              </div>
              <p className="mt-6 text-sm leading-7 text-slate-600">
                Designed to make everyday work clearer: connect business departments, keep access aligned with responsibility, and place explicit policy checks around AI-assisted actions.
              </p>
            </div>
          </div>
        </section>

        <section id="contact" className="scroll-mt-24 bg-white">
          <div className="mx-auto max-w-5xl px-4 py-16 text-center sm:px-6 lg:px-8 lg:py-20">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#4E8D9C]">
              Explore NEXORA
            </p>
            <h2 className="mt-3 text-3xl font-semibold tracking-tight text-[#123458] sm:text-4xl">
              Bring your operations into focus.
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-base leading-7 text-slate-600">
              Create an account to explore the platform, or sign in to continue to your workspace.
            </p>
            <div className="mt-7 flex flex-col justify-center gap-3 sm:flex-row">
              <Button asChild className="bg-[#123458] text-white hover:bg-[#0d2945]">
                <Link to="/register">Get Started</Link>
              </Button>
              <Button asChild variant="outline" className="border-[#123458]/20 text-[#123458]">
                <Link to="/login">Login</Link>
              </Button>
            </div>
          </div>
        </section>
      </main>

      <footer className="bg-[#123458] text-white">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-2 lg:grid-cols-[1.2fr_1fr_1fr_1fr] lg:px-8">
          <div>
            <AppLogoLink to="/" size="md" className="w-44 rounded bg-white p-2" />
            <p className="mt-3 text-sm text-slate-300">{APP_TAGLINE}</p>
          </div>
          <div>
            <h2 className="text-sm font-semibold">Explore</h2>
            <ul className="mt-3 space-y-2 text-sm text-slate-300">
              {NAV_LINKS.map(({ href, label }) => (
                <li key={href}>
                  <a className="transition-colors hover:text-white" href={href}>{label}</a>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h2 className="text-sm font-semibold">Departments</h2>
            <ul className="mt-3 space-y-2 text-sm text-slate-300">
              {DEPARTMENTS.map(({ name }) => (
                <li key={name}>
                  <a
                    className="transition-colors hover:text-white"
                    href={`#department-${name.toLowerCase()}`}
                  >
                    {name}
                  </a>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h2 className="text-sm font-semibold">Your workspace</h2>
            <ul className="mt-3 space-y-2 text-sm text-slate-300">
              <li><Link className="transition-colors hover:text-white" to="/login">Login</Link></li>
              <li><Link className="transition-colors hover:text-white" to="/register">Registration</Link></li>
            </ul>
          </div>
        </div>
        <div className="border-t border-white/10">
          <p className="mx-auto max-w-7xl px-4 py-5 text-xs text-slate-400 sm:px-6 lg:px-8">
            © {new Date().getFullYear()} NEXORA. All rights reserved.
          </p>
        </div>
      </footer>
    </div>
  );
}
