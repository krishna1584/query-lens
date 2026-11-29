/**
 * Small shadcn/ui-style primitives (Card, Button, Badge, Skeleton, Chip).
 * shadcn/ui components are copied source, not a dependency, so they live here.
 */
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import * as React from "react";
import { cn } from "@/lib/utils";

// ---------------------------------------------------------------- Card
export function Card({ className, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("rounded-2xl border bg-card shadow-sm shadow-slate-900/[0.03]", className)} {...p} />;
}
export function CardHeader({ className, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("flex flex-col gap-1 p-5 pb-3", className)} {...p} />;
}
export function CardTitle({ className, ...p }: React.HTMLAttributes<HTMLHeadingElement>) {
  return <h3 className={cn("text-base font-semibold tracking-tight", className)} {...p} />;
}
export function CardDescription({ className, ...p }: React.HTMLAttributes<HTMLParagraphElement>) {
  return <p className={cn("text-sm text-muted-foreground", className)} {...p} />;
}
export function CardContent({ className, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("p-5 pt-0", className)} {...p} />;
}

// ---------------------------------------------------------------- Button
const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-xl text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground hover:opacity-90",
        outline: "border bg-card hover:bg-muted",
        ghost: "hover:bg-muted",
      },
      size: { default: "h-10 px-4", sm: "h-8 px-3 text-xs", icon: "h-9 w-9" },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);
export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}
export function Button({ className, variant, size, asChild, ...p }: ButtonProps) {
  const Comp = asChild ? Slot : "button";
  return <Comp className={cn(buttonVariants({ variant, size }), className)} {...p} />;
}

// ---------------------------------------------------------------- Badge
/** `dot` shows a small colour dot; turn it off when the badge already has an icon. */
export function Badge({ className, color, style, dot = true, ...p }:
  React.HTMLAttributes<HTMLSpanElement> & { color?: string; dot?: boolean }) {
  return (
    <span
      className={cn("inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium", className)}
      style={color ? { borderColor: `color-mix(in srgb, ${color} 45%, transparent)`,
        backgroundColor: `color-mix(in srgb, ${color} 10%, transparent)`, ...style } : style}
      {...p}
    >
      {color && dot && <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: color }} />}
      {p.children}
    </span>
  );
}

// ---------------------------------------------------------------- Skeleton
export function Skeleton({ className, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("animate-pulse rounded-lg bg-muted", className)} {...p} />;
}

// ---------------------------------------------------------------- Chip (toggle)
export function Chip({ active, color, className, children, ...p }:
  React.ButtonHTMLAttributes<HTMLButtonElement> & { active: boolean; color?: string }) {
  return (
    <button
      type="button"
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-sm transition-all",
        active ? "font-medium shadow-sm" : "text-muted-foreground hover:bg-muted",
        className,
      )}
      style={active && color ? { borderColor: color, backgroundColor: `color-mix(in srgb, ${color} 10%, transparent)` } : undefined}
      {...p}
    >
      {color && <span className="h-2 w-2 rounded-full" style={{ backgroundColor: color, opacity: active ? 1 : 0.5 }} />}
      {children}
    </button>
  );
}

// ---------------------------------------------------------------- Select (styled native)
export function Select({ className, ...p }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn("h-10 rounded-xl border bg-card px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring", className)}
      {...p}
    />
  );
}

export function SectionTitle({ eyebrow, title, desc }: { eyebrow?: string; title: string; desc?: React.ReactNode }) {
  return (
    <div className="mb-6">
      {eyebrow && <div className="mb-1 text-xs font-semibold uppercase tracking-wider text-primary">{eyebrow}</div>}
      <h2 className="text-2xl font-semibold tracking-tight">{title}</h2>
      {desc && <p className="mt-1 max-w-3xl text-muted-foreground">{desc}</p>}
    </div>
  );
}
