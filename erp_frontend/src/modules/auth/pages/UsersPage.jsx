import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  adminCreateUser,
  adminDeleteUser,
  adminUpdateUserDepartment,
  adminUpdateUserRole,
  fetchAllUsers,
} from "@/modules/auth/services/authService";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { TablePagination } from "@/shared/components/DataTable/TablePagination";
import { FormField } from "@/shared/components/Form/FormField";
import { SelectField } from "@/shared/components/Form/SelectField";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/shared/components/ui/table";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/shared/components/ui/select";
import { Skeleton } from "@/shared/components/ui/skeleton";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { shortId } from "@/shared/utils/format";
import { DEPARTMENTS, ROLES } from "@/shared/constants/departments";
import {
  Pencil,
  Plus,
  RefreshCw,
  Shield,
  Trash2,
  UserCheck,
  Users,
} from "lucide-react";

const ROLE_VARIANT = {
  admin: "destructive",
  manager: "default",
  employee: "secondary",
};

const DEPT_VARIANT = {
  production: "outline",
  purchasing: "outline",
  inventory: "outline",
  sales: "outline",
};

function RoleBadge({ role }) {
  return (
    <Badge variant={ROLE_VARIANT[role] ?? "secondary"} className="capitalize">
      {role}
    </Badge>
  );
}

function DeptBadge({ dept }) {
  return (
    <Badge variant={DEPT_VARIANT[dept] ?? "outline"} className="capitalize">
      {dept}
    </Badge>
  );
}

/** Inline editable cell for role or department. */
function InlineSelect({ value, options, onCommit, disabled }) {
  const [open, setOpen] = useState(false);
  const [saving, setSaving] = useState(false);

  async function handleChange(next) {
    if (next === value) { setOpen(false); return; }
    setSaving(true);
    try {
      await onCommit(next);
    } finally {
      setSaving(false);
      setOpen(false);
    }
  }

  if (!open && !saving) {
    return (
      <button
        type="button"
        disabled={disabled}
        onClick={() => setOpen(true)}
        className="group flex items-center gap-1 rounded-md px-1 py-0.5 text-left transition-colors hover:bg-muted disabled:pointer-events-none disabled:opacity-50"
        title="Click to edit"
      >
        <span>{value}</span>
        <Pencil className="h-3 w-3 opacity-0 transition-opacity group-hover:opacity-60" />
      </button>
    );
  }

  return (
    <Select value={value} onValueChange={handleChange} open={open} onOpenChange={setOpen}>
      <SelectTrigger className="h-7 w-36 text-xs">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {options.map((o) => (
          <SelectItem key={o.value} value={o.value} className="text-xs">
            {o.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

/** Admin-only user management page. */
export function UsersPage() {
  const { t } = useTranslation();
  const { user: currentUser } = useAuth();

  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState(null);
  const [query, setQuery] = useState("");
  const [deptFilter, setDeptFilter] = useState("all");
  const [roleFilter, setRoleFilter] = useState("all");
  const [actionError, setActionError] = useState(null);
  const [dialog, setDialog] = useState(null); // null | "create"
  const [deletingId, setDeletingId] = useState(null);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  const load = useCallback(async () => {
    setLoading(true);
    setPageError(null);
    try {
      const data = await fetchAllUsers();
      setUsers(data);
    } catch (err) {
      setPageError(getApiErrorMessage(err, "Failed to load users"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return users.filter((u) => {
      if (deptFilter !== "all" && u.department !== deptFilter) return false;
      if (roleFilter !== "all" && u.role !== roleFilter) return false;
      if (!q) return true;
      return (
        u.first_name.toLowerCase().includes(q) ||
        u.last_name.toLowerCase().includes(q) ||
        u.username.toLowerCase().includes(q) ||
        u.email.toLowerCase().includes(q)
      );
    });
  }, [users, query, deptFilter, roleFilter]);

  useEffect(() => {
    setPage(1);
  }, [query, deptFilter, roleFilter, pageSize]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize) || 1);
  const pageRows = useMemo(() => {
    const start = (page - 1) * pageSize;
    return filtered.slice(start, start + pageSize);
  }, [filtered, page, pageSize]);

  const stats = useMemo(() => ({
    total: users.length,
    admins: users.filter((u) => u.role === "admin").length,
    managers: users.filter((u) => u.role === "manager").length,
    employees: users.filter((u) => u.role === "employee").length,
  }), [users]);

  async function handleRoleChange(userId, role) {
    setActionError(null);
    try {
      const updated = await adminUpdateUserRole(userId, role);
      setUsers((prev) => prev.map((u) => u.user_id === userId ? updated : u));
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Failed to update role"));
    }
  }

  async function handleDeptChange(userId, department) {
    setActionError(null);
    try {
      const updated = await adminUpdateUserDepartment(userId, department);
      setUsers((prev) => prev.map((u) => u.user_id === userId ? updated : u));
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Failed to update department"));
    }
  }

  async function handleDelete(user) {
    if (!window.confirm(`Permanently delete user "${user.username}"? This cannot be undone.`)) return;
    setActionError(null);
    setDeletingId(user.user_id);
    try {
      await adminDeleteUser(user.user_id);
      setUsers((prev) => prev.filter((u) => u.user_id !== user.user_id));
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Delete failed"));
    } finally {
      setDeletingId(null);
    }
  }

  const hasFilters = query.trim() || deptFilter !== "all" || roleFilter !== "all";

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border/60 pb-5">
        <div className="max-w-2xl space-y-1.5">
          <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{t("users.title")}</h1>
          <p className="text-sm leading-relaxed text-muted-foreground sm:text-base">
            {t("users.subtitle")}
          </p>
        </div>
        <Button onClick={() => setDialog("create")}>
          <Plus className="mr-2 h-4 w-4" />
          {t("users.newUser")}
        </Button>
      </div>

      {/* KPI strip */}
      <div className="grid gap-4 sm:grid-cols-4">
        <StatCard icon={Users} label={t("users.totalUsers")} value={stats.total} loading={loading} />
        <StatCard icon={Shield} label={t("users.admins")} value={stats.admins} loading={loading} />
        <StatCard icon={UserCheck} label={t("users.managers")} value={stats.managers} loading={loading} />
        <StatCard icon={Users} label={t("users.employees")} value={stats.employees} loading={loading} />
      </div>

      {/* Main table card */}
      <Card>
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3 space-y-0">
          <div>
            <CardTitle>{t("users.team")}</CardTitle>
            <CardDescription>{t("users.teamHint")}</CardDescription>
          </div>
          <Button variant="outline" size="sm" onClick={load} disabled={loading}>
            <RefreshCw className={`mr-2 h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            {t("common.reload")}
          </Button>
        </CardHeader>

        <CardContent className="space-y-4">
          {/* Filters */}
          <div className="flex flex-wrap gap-3">
            <div className="flex-1 min-w-52">
              <SearchInput
                value={query}
                onChange={setQuery}
                onClear={() => setQuery("")}
                placeholder="Search by name, username, or email…"
              />
            </div>
            <div className="w-40">
              <Select value={deptFilter} onValueChange={setDeptFilter}>
                <SelectTrigger className="h-9 text-sm">
                  <SelectValue placeholder="Department" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All departments</SelectItem>
                  {DEPARTMENTS.map((d) => (
                    <SelectItem key={d.value} value={d.value}>{d.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="w-36">
              <Select value={roleFilter} onValueChange={setRoleFilter}>
                <SelectTrigger className="h-9 text-sm">
                  <SelectValue placeholder="Role" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All roles</SelectItem>
                  {ROLES.map((r) => (
                    <SelectItem key={r.value} value={r.value}>{r.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            {hasFilters && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => { setQuery(""); setDeptFilter("all"); setRoleFilter("all"); }}
              >
                Clear filters
              </Button>
            )}
          </div>

          {/* Errors */}
          {pageError && (
            <Alert variant="destructive">
              <AlertDescription>{pageError}</AlertDescription>
            </Alert>
          )}
          {actionError && (
            <Alert variant="destructive">
              <AlertDescription>{actionError}</AlertDescription>
            </Alert>
          )}

          {/* Table */}
          {loading ? (
            <UserTableSkeleton />
          ) : filtered.length === 0 ? (
            <EmptyState hasFilters={hasFilters} onClear={() => { setQuery(""); setDeptFilter("all"); setRoleFilter("all"); }} />
          ) : (
            <div className="space-y-3">
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="w-[200px]">Name</TableHead>
                    <TableHead>Username</TableHead>
                    <TableHead className="hidden md:table-cell">Email</TableHead>
                    <TableHead>Department</TableHead>
                    <TableHead>Role</TableHead>
                    <TableHead className="hidden sm:table-cell w-[90px] font-mono text-xs text-muted-foreground">ID</TableHead>
                    <TableHead className="w-[60px]" />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {pageRows.map((u) => {
                    const isSelf = u.user_id === currentUser?.user_id;
                    const isDeleting = deletingId === u.user_id;
                    return (
                      <TableRow
                        key={u.user_id}
                        className={isSelf ? "bg-muted/30" : undefined}
                      >
                        {/* Name */}
                        <TableCell>
                          <div className="flex items-center gap-2">
                            <UserAvatar user={u} size="sm" />
                            <span className="font-medium text-sm">
                              {u.first_name} {u.last_name}
                              {isSelf && (
                                <span className="ml-1.5 text-xs text-muted-foreground font-normal">(you)</span>
                              )}
                            </span>
                          </div>
                        </TableCell>

                        {/* Username */}
                        <TableCell className="text-sm text-muted-foreground font-mono">
                          {u.username}
                        </TableCell>

                        {/* Email */}
                        <TableCell className="hidden md:table-cell text-sm text-muted-foreground truncate max-w-[200px]">
                          {u.email}
                        </TableCell>

                        {/* Department — inline editable */}
                        <TableCell>
                          <InlineSelect
                            value={u.department}
                            options={DEPARTMENTS}
                            onCommit={(dept) => handleDeptChange(u.user_id, dept)}
                            disabled={isSelf}
                          />
                        </TableCell>

                        {/* Role — inline editable */}
                        <TableCell>
                          <InlineSelect
                            value={u.role}
                            options={ROLES}
                            onCommit={(role) => handleRoleChange(u.user_id, role)}
                            disabled={isSelf}
                          />
                        </TableCell>

                        {/* Short ID */}
                        <TableCell className="hidden sm:table-cell font-mono text-xs text-muted-foreground">
                          {shortId(u.user_id)}
                        </TableCell>

                        {/* Delete */}
                        <TableCell>
                          <Button
                            type="button"
                            size="icon"
                            variant="ghost"
                            aria-label={`Delete ${u.username}`}
                            disabled={isSelf || isDeleting}
                            onClick={() => handleDelete(u)}
                          >
                            <Trash2 className="h-4 w-4 text-destructive" />
                          </Button>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>
            {filtered.length > 10 ? (
              <TablePagination
                page={Math.min(page, pageCount)}
                pageCount={pageCount}
                pageSize={pageSize}
                total={filtered.length}
                onPageChange={setPage}
                onPageSizeChange={setPageSize}
              />
            ) : null}
            </div>
          )}

          {/* Result count */}
          {!loading && filtered.length > 0 && filtered.length <= 10 && (
            <p className="text-xs text-muted-foreground">
              Showing {filtered.length} of {users.length} user{users.length !== 1 ? "s" : ""}
            </p>
          )}
        </CardContent>
      </Card>

      {/* Create user dialog */}
      {dialog === "create" && (
        <CreateUserDialog
          onClose={() => setDialog(null)}
          onSuccess={(newUser) => {
            setUsers((prev) => [...prev, newUser]);
            setDialog(null);
          }}
        />
      )}
    </div>
  );
}

/* ─── Sub-components ──────────────────────────────────────────────────────── */

function StatCard({ icon: Icon, label, value, loading }) {
  return (
    <Card>
      <CardContent className="flex items-center gap-4 pt-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-muted">
          <Icon className="h-5 w-5 text-muted-foreground" />
        </div>
        <div>
          <p className="text-sm text-muted-foreground">{label}</p>
          {loading ? (
            <Skeleton className="mt-1 h-6 w-8" />
          ) : (
            <p className="text-2xl font-bold tabular-nums">{value}</p>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

function UserAvatar({ user, size = "md" }) {
  const initials = `${user.first_name?.[0] ?? ""}${user.last_name?.[0] ?? ""}`.toUpperCase();
  const sz = size === "sm" ? "h-7 w-7 text-[10px]" : "h-9 w-9 text-xs";
  return (
    <div className={`${sz} flex shrink-0 items-center justify-center rounded-full bg-muted font-semibold text-muted-foreground`}>
      {initials || "?"}
    </div>
  );
}

function UserTableSkeleton() {
  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            {["Name", "Username", "Email", "Department", "Role", "ID", ""].map((h) => (
              <TableHead key={h}>{h}</TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {Array.from({ length: 5 }).map((_, i) => (
            <TableRow key={i}>
              <TableCell><Skeleton className="h-4 w-32" /></TableCell>
              <TableCell><Skeleton className="h-4 w-24" /></TableCell>
              <TableCell className="hidden md:table-cell"><Skeleton className="h-4 w-40" /></TableCell>
              <TableCell><Skeleton className="h-5 w-20" /></TableCell>
              <TableCell><Skeleton className="h-5 w-16" /></TableCell>
              <TableCell className="hidden sm:table-cell"><Skeleton className="h-4 w-20" /></TableCell>
              <TableCell><Skeleton className="h-7 w-7 rounded-md" /></TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

function EmptyState({ hasFilters, onClear }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <Users className="h-10 w-10 text-muted-foreground" />
      <h3 className="mt-4 text-sm font-semibold">No users found</h3>
      <p className="mt-1 text-sm text-muted-foreground">
        {hasFilters ? "Try adjusting your filters." : "No user accounts exist yet."}
      </p>
      {hasFilters && (
        <Button variant="outline" size="sm" className="mt-4" onClick={onClear}>
          Clear filters
        </Button>
      )}
    </div>
  );
}

function CreateUserDialog({ onClose, onSuccess }) {
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    username: "",
    password: "",
    department: "",
    role: "employee",
  });
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  function set(field) {
    return (e) => setForm((prev) => ({ ...prev, [field]: e.target.value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    try {
      const created = await adminCreateUser(form);
      onSuccess(created);
    } catch (ex) {
      setErr(getApiErrorMessage(ex, "Failed to create user"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppDialog
      open
      onOpenChange={onClose}
      title="Create user"
      description="Add a new employee account. The user can change their password after first login."
    >
      <form onSubmit={handleSubmit} className="space-y-4 pt-2">
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            label="First name"
            id="cu_first"
            value={form.first_name}
            onChange={set("first_name")}
            required
            placeholder="John"
          />
          <FormField
            label="Last name"
            id="cu_last"
            value={form.last_name}
            onChange={set("last_name")}
            required
            placeholder="Doe"
          />
        </div>
        <FormField
          label="Email"
          id="cu_email"
          type="email"
          value={form.email}
          onChange={set("email")}
          required
          placeholder="john.doe@company.com"
        />
        <FormField
          label="Username"
          id="cu_username"
          value={form.username}
          onChange={set("username")}
          required
          placeholder="johndoe"
        />
        <FormField
          label="Password"
          id="cu_password"
          type="password"
          value={form.password}
          onChange={set("password")}
          required
          placeholder="Min. 8 characters"
        />
        <div className="grid gap-4 sm:grid-cols-2">
          <SelectField
            label="Department"
            value={form.department}
            onValueChange={(v) => setForm((prev) => ({ ...prev, department: v }))}
            placeholder="Select department"
            required
            options={DEPARTMENTS}
          />
          <SelectField
            label="Role"
            value={form.role}
            onValueChange={(v) => setForm((prev) => ({ ...prev, role: v }))}
            options={ROLES}
          />
        </div>
        {err && (
          <Alert variant="destructive">
            <AlertDescription>{err}</AlertDescription>
          </Alert>
        )}
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="outline" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving}>
            {saving ? "Creating…" : "Create user"}
          </Button>
        </div>
      </form>
    </AppDialog>
  );
}
