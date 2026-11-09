/**
 * Standard Accessible Button component with variants.
 */
export function Button({
  children,
  variant = 'primary',
  size = 'md',
  className = '',
  disabled = false,
  loading = false,
  icon: Icon,
  type = 'button',
  onClick,
  ...props
}) {
  const baseStyles = 'inline-flex items-center justify-center font-medium rounded-lg transition-colors focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-[#06070a] disabled:opacity-50 disabled:pointer-events-none select-none';

  const variants = {
    primary: 'bg-white text-black hover:bg-neutral-200 focus:ring-white',
    secondary: 'bg-[#1a1d24] text-white hover:bg-[#222631] border border-[#2d3340] focus:ring-slate-400',
    ghost: 'bg-transparent text-slate-300 hover:text-white hover:bg-[#1a1d24] focus:ring-slate-400',
    danger: 'bg-red-600 text-white hover:bg-red-500 focus:ring-red-500',
    accent: 'bg-[#c6f432] text-black font-semibold hover:bg-[#b0de23] focus:ring-[#c6f432]',
  };

  const sizes = {
    sm: 'text-xs px-2.5 py-1.5 gap-1.5',
    md: 'text-sm px-4 py-2 gap-2',
    lg: 'text-base px-5 py-2.5 gap-2.5',
  };

  return (
    <button
      type={type}
      disabled={disabled || loading}
      onClick={onClick}
      className={`${baseStyles} ${variants[variant] || variants.primary} ${sizes[size] || sizes.md} ${className}`}
      {...props}
    >
      {loading ? (
        <span className="inline-block w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
      ) : Icon ? (
        <Icon className="w-4 h-4 shrink-0" />
      ) : null}
      <span>{children}</span>
    </button>
  );
}

/**
 * Card surface container.
 */
export function Card({ children, className = '', hover = false, ...props }) {
  return (
    <div
      className={`bg-[#0d0e12] border border-[#1e222b] rounded-xl p-5 ${
        hover ? 'hover:border-[#2d3340] transition-colors' : ''
      } ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}

/**
 * Metric / Stat Card.
 */
export function StatCard({ label, value, change, icon: Icon, description, trend = 'neutral' }) {
  const trendColors = {
    positive: 'text-emerald-400',
    negative: 'text-rose-400',
    neutral: 'text-slate-400',
  };

  return (
    <Card className="flex flex-col justify-between">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">{label}</span>
        {Icon && (
          <div className="w-8 h-8 rounded-lg bg-[#1a1d24] border border-[#2d3340] flex items-center justify-center text-slate-300">
            <Icon className="w-4 h-4" />
          </div>
        )}
      </div>
      <div className="mt-4">
        <div className="text-2xl font-bold text-white tracking-tight">{value}</div>
        {(change || description) && (
          <div className="mt-1 flex items-center gap-1.5 text-xs">
            {change && <span className={`font-semibold ${trendColors[trend] || trendColors.neutral}`}>{change}</span>}
            {description && <span className="text-slate-500">{description}</span>}
          </div>
        )}
      </div>
    </Card>
  );
}

/**
 * Status Badge / Pill.
 */
export function Badge({ children, variant = 'neutral', size = 'sm', className = '' }) {
  const variants = {
    neutral: 'bg-[#1a1d24] text-slate-300 border-[#2d3340]',
    success: 'bg-emerald-950/40 text-emerald-300 border-emerald-800/40',
    warning: 'bg-amber-950/40 text-amber-300 border-amber-800/40',
    danger: 'bg-rose-950/40 text-rose-300 border-rose-800/40',
    accent: 'bg-[#c6f432]/10 text-[#c6f432] border-[#c6f432]/30',
    sky: 'bg-sky-950/40 text-sky-300 border-sky-800/40',
  };

  const sizes = {
    sm: 'text-xs px-2 py-0.5',
    md: 'text-sm px-2.5 py-1',
  };

  return (
    <span
      className={`inline-flex items-center gap-1 font-medium border rounded-full ${variants[variant] || variants.neutral} ${sizes[size] || sizes.sm} ${className}`}
    >
      {children}
    </span>
  );
}

/**
 * Empty state placeholder.
 */
export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="text-center py-12 px-4 border border-dashed border-[#1e222b] rounded-xl bg-[#090a0d]">
      {Icon && (
        <div className="w-12 h-12 rounded-full bg-[#13151b] border border-[#2d3340] mx-auto flex items-center justify-center text-slate-400 mb-3">
          <Icon className="w-6 h-6" />
        </div>
      )}
      <h3 className="text-sm font-semibold text-white">{title}</h3>
      {description && <p className="text-xs text-slate-400 max-w-sm mx-auto mt-1">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
