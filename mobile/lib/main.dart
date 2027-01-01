import 'dart:typed_data';

// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:image/image.dart' as img;
import 'package:image_picker/image_picker.dart';
import 'package:share_plus/share_plus.dart';
import 'package:uuid/uuid.dart';

import 'core/api_client.dart';
import 'core/form_choices.dart';
import 'core/google_login.dart';

void main() => runApp(const RedBricksApp());

class RedBricksApp extends StatefulWidget {
  const RedBricksApp({super.key});

  @override
  State<RedBricksApp> createState() => _RedBricksAppState();
}

class _RedBricksAppState extends State<RedBricksApp> {
  final ApiClient api = ApiClient();
  Map<String, dynamic>? user;
  bool loading = true;
  String? restoreError;

  @override
  void initState() {
    super.initState();
    _restore();
  }

  Future<void> _restore() async {
    setState(() {
      loading = true;
      restoreError = null;
    });
    await api.restore();
    try {
      user = await api.me();
      await api.syncPendingSubmissions();
    } on ApiException catch (e) {
      if (e.statusCode == 401) {
        await api.clearSession();
      } else {
        restoreError = e.message;
      }
    } catch (_) {
      restoreError = "Could not restore your session. Please retry.";
    }
    if (mounted) setState(() => loading = false);
  }

  void _signedIn(Map<String, dynamic> value) {
    setState(() {
      user = value;
      loading = false;
    });
  }

  Future<void> _signOut() async {
    await api.logout();
    if (mounted) setState(() => user = null);
  }

  @override
  Widget build(BuildContext context) {
    const brick = Color(0xFF963B2F);
    return MaterialApp(
      title: 'Red Bricks',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: brick),
        useMaterial3: true,
        inputDecorationTheme: const InputDecorationTheme(
          border: OutlineInputBorder(),
          filled: true,
        ),
      ),
      home: loading
          ? const Scaffold(body: Center(child: CircularProgressIndicator()))
          : restoreError != null
              ? Scaffold(
                  body: Center(
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                  Text(restoreError!),
                  FilledButton(
                      onPressed: _restore,
                      child: const Text("Retry connection")),
                  TextButton(
                      onPressed: () async {
                        await api.clearSession();
                        if (mounted)
                          setState(() {
                            restoreError = null;
                            user = null;
                          });
                      },
                      child: const Text("Sign out")),
                ])))
              : user == null
                  ? LoginScreen(api: api, onSignedIn: _signedIn)
                  : HomeScreen(api: api, user: user!, onSignOut: _signOut),
    );
  }
}

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.api, required this.onSignedIn});
  final ApiClient api;
  final ValueChanged<Map<String, dynamic>> onSignedIn;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final username = TextEditingController();
  final password = TextEditingController();
  bool busy = false;
  bool obscure = true;
  String? error;

  @override
  void dispose() {
    username.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> _googleLogin() async {
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final token = await EmployeeGoogleLogin.token(widget.api);
      await widget.api.googleLogin(token);
      final profile = await widget.api.me();
      await widget.api.syncPendingSubmissions();
      if (mounted) widget.onSignedIn(profile);
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> _login() async {
    if (username.text.trim().isEmpty || password.text.isEmpty) {
      setState(() => error = 'Enter your username and password.');
      return;
    }
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await widget.api.login(username.text.trim(), password.text);
      final profile = await widget.api.me();
      await widget.api.syncPendingSubmissions();
      widget.onSignedIn(profile);
    } on ApiException catch (e) {
      setState(() => error =
          e.statusCode == 401 ? 'Incorrect username or password.' : e.message);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        body: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 420),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Icon(Icons.grid_view_rounded,
                        size: 54, color: Color(0xFF963B2F)),
                    const SizedBox(height: 12),
                    const Text('Red Bricks',
                        textAlign: TextAlign.center,
                        style: TextStyle(
                            fontSize: 30, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 6),
                    Text('Employee login',
                        textAlign: TextAlign.center,
                        style: TextStyle(
                            color: Theme.of(context).colorScheme.secondary)),
                    const SizedBox(height: 32),
                    TextField(
                      controller: username,
                      textInputAction: TextInputAction.next,
                      decoration: const InputDecoration(
                          labelText: 'Username',
                          prefixIcon: Icon(Icons.person_outline)),
                    ),
                    const SizedBox(height: 14),
                    TextField(
                      controller: password,
                      obscureText: obscure,
                      onSubmitted: (_) => busy ? null : _login(),
                      decoration: InputDecoration(
                        labelText: 'Password',
                        prefixIcon: const Icon(Icons.lock_outline),
                        suffixIcon: IconButton(
                          onPressed: () => setState(() => obscure = !obscure),
                          icon: Icon(obscure
                              ? Icons.visibility
                              : Icons.visibility_off),
                        ),
                      ),
                    ),
                    if (error != null) ...[
                      const SizedBox(height: 12),
                      Text(error!,
                          style: TextStyle(
                              color: Theme.of(context).colorScheme.error)),
                    ],
                    OutlinedButton(
                        onPressed: busy ? null : _googleLogin,
                        child: const Text('Sign in with Google')),
                    const Text(
                        'First time? Sign in below, then link Google from your home screen.',
                        textAlign: TextAlign.center),
                    const SizedBox(height: 22),
                    FilledButton(
                      onPressed: busy ? null : _login,
                      child: Padding(
                        padding: const EdgeInsets.symmetric(vertical: 13),
                        child: busy
                            ? const SizedBox(
                                width: 20,
                                height: 20,
                                child:
                                    CircularProgressIndicator(strokeWidth: 2))
                            : const Text('Sign in'),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      );
}

class HomeScreen extends StatefulWidget {
  const HomeScreen(
      {super.key,
      required this.api,
      required this.user,
      required this.onSignOut});
  final ApiClient api;
  final Map<String, dynamic> user;
  final Future<void> Function() onSignOut;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int pendingCount = 0;
  bool queueLoading = true;
  bool syncing = false;
  String? queueError;

  @override
  void initState() {
    super.initState();
    _loadPendingCount();
  }

  Future<void> _loadPendingCount() async {
    try {
      final count = await widget.api.pendingSubmissionCountForCurrentUser();
      if (!mounted) return;
      setState(() {
        pendingCount = count;
        queueLoading = false;
        queueError = null;
      });
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() {
        queueLoading = false;
        queueError = error.message;
      });
    }
  }

  Future<void> _syncPending() async {
    setState(() {
      syncing = true;
      queueError = null;
    });
    try {
      final remaining = await widget.api.syncPendingSubmissions();
      if (!mounted) return;
      setState(() {
        pendingCount = remaining;
        queueLoading = false;
        queueError = remaining == 0
            ? null
            : 'Some entries could not be sent. Check your connection and retry.';
      });
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() => queueError = error.message);
    } finally {
      if (mounted) setState(() => syncing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final permissions =
        (widget.user['permissions'] as List<dynamic>? ?? []).cast<String>();
    final isAdmin = widget.user['is_admin'] == true;
    final modules =
        <({String title, String subtitle, IconData icon, Widget screen})>[];
    if (isAdmin || permissions.contains('production')) {
      modules.add((
        title: 'Production',
        subtitle: 'Record production',
        icon: Icons.factory_outlined,
        screen: ProductionForm(api: widget.api)
      ));
    }
    if (isAdmin || permissions.contains('sales')) {
      modules.add((
        title: 'Sales',
        subtitle: 'Record a sale',
        icon: Icons.local_shipping_outlined,
        screen: SalesForm(api: widget.api)
      ));
    }
    if (isAdmin || permissions.contains('worker_payment')) {
      modules.add((
        title: 'Worker payments',
        subtitle: 'Record a worker payment',
        icon: Icons.payments_outlined,
        screen: PaymentForm(api: widget.api)
      ));
    }
    return Scaffold(
      appBar: AppBar(
        title: const Text('Red Bricks'),
        actions: [
          IconButton(
              tooltip: 'Sign out',
              onPressed: widget.onSignOut,
              icon: const Icon(Icons.logout))
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(
              'Hello, ${widget.user['display_name'] ?? widget.user['username']}',
              style:
                  const TextStyle(fontSize: 23, fontWeight: FontWeight.bold)),
          const SizedBox(height: 5),
          TextButton.icon(
            icon: const Icon(Icons.account_circle_outlined),
            label: const Text('Link Google account'),
            onPressed: () => Navigator.push(
                context,
                MaterialPageRoute<void>(
                    builder: (_) => LinkGoogleScreen(api: widget.api))),
          ),
          Text(isAdmin ? 'Administrator account' : 'Employee account',
              style: TextStyle(color: Theme.of(context).colorScheme.secondary)),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(children: [
                    Icon(pendingCount > 0
                        ? Icons.cloud_upload_outlined
                        : Icons.cloud_done_outlined),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        queueLoading
                            ? 'Checking pending entries...'
                            : pendingCount > 0
                                ? 'Pending entries: $pendingCount'
                                : 'All entries synced',
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                    if (syncing || queueLoading)
                      const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2)),
                  ]),
                  if (queueError != null) ...[
                    const SizedBox(height: 8),
                    Text(queueError!,
                        style: TextStyle(
                            color: Theme.of(context).colorScheme.error)),
                  ],
                  if (pendingCount > 0) ...[
                    const SizedBox(height: 10),
                    Align(
                      alignment: Alignment.centerRight,
                      child: OutlinedButton.icon(
                        onPressed:
                            syncing || queueLoading ? null : _syncPending,
                        icon: const Icon(Icons.sync),
                        label: const Text('Sync now'),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          const Text('Choose a task',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
          const SizedBox(height: 12),
          if (modules.isEmpty)
            const Card(
                child: Padding(
                    padding: EdgeInsets.all(18),
                    child: Text(
                        'No forms are enabled for this account. Contact your administrator.'))),
          for (final module in modules)
            Card(
              clipBehavior: Clip.antiAlias,
              child: ListTile(
                contentPadding:
                    const EdgeInsets.symmetric(horizontal: 18, vertical: 10),
                leading: CircleAvatar(child: Icon(module.icon)),
                title: Text(module.title,
                    style: const TextStyle(fontWeight: FontWeight.w600)),
                subtitle: Text(module.subtitle),
                trailing: const Icon(Icons.chevron_right),
                onTap: () async {
                  await Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => module.screen));
                  await _loadPendingCount();
                },
              ),
            ),
          if (isAdmin) ...[
            const SizedBox(height: 12),
            Card(
                child: ListTile(
              leading: const Icon(Icons.admin_panel_settings_outlined),
              title: const Text('Administration'),
              subtitle: const Text(
                  'Manage employees, customers and spreadsheet sync'),
              onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                  builder: (_) => AdminHubScreen(api: widget.api))),
            )),
          ],
        ],
      ),
    );
  }
}

class AdminHubScreen extends StatelessWidget {
  const AdminHubScreen({super.key, required this.api});
  final ApiClient api;
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Administration')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          _tile(context, 'Manage employees', EmployeeAdminScreen(api: api)),
          _tile(context, 'Manage customers', CustomerAdminScreen(api: api)),
          _tile(context, 'Review entries', SubmissionReviewScreen(api: api)),
          _tile(context, 'Spreadsheet sync', SyncAdminScreen(api: api)),
        ]),
      );
  Widget _tile(BuildContext context, String title, Widget page) => Card(
          child: ListTile(
        title: Text(title),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => Navigator.push(
            context, MaterialPageRoute<void>(builder: (_) => page)),
      ));
}

class EmployeeAdminScreen extends StatefulWidget {
  const EmployeeAdminScreen({super.key, required this.api});
  final ApiClient api;
  @override
  State<EmployeeAdminScreen> createState() => _EmployeeAdminScreenState();
}

class _EmployeeAdminScreenState extends State<EmployeeAdminScreen> {
  List<dynamic> items = [];
  bool loading = true;
  String? error;
  static const labels = {
    'production': 'Production',
    'sales': 'Sales',
    'worker_payment': 'Worker payment'
  };
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final data = await widget.api.adminEmployees();
      if (mounted)
        setState(() {
          items = data;
          loading = false;
          error = null;
        });
    } on ApiException catch (e) {
      if (mounted)
        setState(() {
          error = e.message;
          loading = false;
        });
    }
  }

  Future<void> _add() async {
    final u = TextEditingController(),
        n = TextEditingController(),
        p = TextEditingController();
    final selected = <String>{};
    const options = {
      'production': 'Production',
      'sales': 'Sales',
      'worker_payment': 'Worker payment'
    };
    final ok = await showDialog<bool>(
        context: context,
        builder: (dialogContext) => StatefulBuilder(
            builder: (context, refresh) => AlertDialog(
                  title: const Text('New employee'),
                  content: SingleChildScrollView(
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                    TextField(
                        controller: u,
                        decoration:
                            const InputDecoration(labelText: 'Username')),
                    TextField(
                        controller: n,
                        decoration:
                            const InputDecoration(labelText: 'Employee name')),
                    TextField(
                        controller: p,
                        obscureText: true,
                        decoration: const InputDecoration(
                            labelText: 'Temporary password (4+ characters)')),
                    const SizedBox(height: 12),
                    const Align(
                        alignment: Alignment.centerLeft,
                        child: Text('Form permissions',
                            style: TextStyle(fontWeight: FontWeight.w600))),
                    for (final entry in options.entries)
                      CheckboxListTile(
                        contentPadding: EdgeInsets.zero,
                        title: Text(entry.value),
                        value: selected.contains(entry.key),
                        onChanged: (value) => refresh(() {
                          if (value == true) {
                            selected.add(entry.key);
                          } else {
                            selected.remove(entry.key);
                          }
                        }),
                      ),
                  ])),
                  actions: [
                    TextButton(
                        onPressed: () => Navigator.pop(dialogContext, false),
                        child: const Text('Cancel')),
                    FilledButton(
                        onPressed: () => Navigator.pop(dialogContext, true),
                        child: const Text('Add')),
                  ],
                )));
    if (ok == true) {
      if (u.text.trim().isEmpty ||
          n.text.trim().isEmpty ||
          p.text.runes.length < 4) {
        if (mounted)
          setState(() => error =
              'Username, name and a password of at least 4 characters are required.');
      } else {
        try {
          await widget.api.createEmployee({
            'username': u.text.trim(),
            'display_name': n.text.trim(),
            'temporary_password': p.text,
            'permissions': selected.toList(),
          });
          await _load();
        } on ApiException catch (e) {
          if (mounted) setState(() => error = e.message);
        }
      }
    }
    u.dispose();
    n.dispose();
    p.dispose();
  }

  Future<void> _permissions(Map<String, dynamic> item) async {
    final selected =
        (item['permissions'] as List<dynamic>? ?? []).cast<String>().toSet();
    const options = {
      'production': 'Production',
      'sales': 'Sales',
      'worker_payment': 'Worker payment'
    };
    final ok = await showDialog<bool>(
        context: context,
        builder: (dialogContext) => StatefulBuilder(
            builder: (context, refresh) => AlertDialog(
                  title: const Text('Change permissions'),
                  content: Column(mainAxisSize: MainAxisSize.min, children: [
                    for (final entry in options.entries)
                      CheckboxListTile(
                        contentPadding: EdgeInsets.zero,
                        title: Text(entry.value),
                        value: selected.contains(entry.key),
                        onChanged: (value) => refresh(() {
                          if (value == true) {
                            selected.add(entry.key);
                          } else {
                            selected.remove(entry.key);
                          }
                        }),
                      ),
                  ]),
                  actions: [
                    TextButton(
                        onPressed: () => Navigator.pop(dialogContext, false),
                        child: const Text('Cancel')),
                    FilledButton(
                        onPressed: () => Navigator.pop(dialogContext, true),
                        child: const Text('Save')),
                  ],
                )));
    if (ok == true) {
      try {
        await widget.api.updateEmployee(
            item['id'] as String, {'permissions': selected.toList()});
        await _load();
      } on ApiException catch (e) {
        if (mounted) setState(() => error = e.message);
      }
    }
  }

  Future<void> _active(Map<String, dynamic> item, bool value) async {
    try {
      await widget.api
          .updateEmployee(item['id'] as String, {'is_active': value});
      await _load();
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> _reset(Map<String, dynamic> item) async {
    final p = TextEditingController();
    final ok = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
              title: const Text('Reset password'),
              content: TextField(
                  controller: p,
                  obscureText: true,
                  decoration: const InputDecoration(
                      labelText: 'New password (4+ characters)')),
              actions: [
                TextButton(
                    onPressed: () => Navigator.pop(c, false),
                    child: const Text('Cancel')),
                FilledButton(
                    onPressed: () => Navigator.pop(c, true),
                    child: const Text('Reset'))
              ],
            ));
    if (ok == true) {
      try {
        await widget.api.resetEmployeePassword(item['id'] as String, p.text);
        if (mounted)
          ScaffoldMessenger.of(context)
              .showSnackBar(const SnackBar(content: Text('Password reset.')));
      } on ApiException catch (e) {
        if (mounted) setState(() => error = e.message);
      }
    }
    p.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Employees')),
        floatingActionButton: FloatingActionButton.extended(
            onPressed: _add,
            icon: const Icon(Icons.person_add),
            label: const Text('Add employee')),
        body: loading
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(padding: const EdgeInsets.all(16), children: [
                  if (error != null) Text(error!),
                  for (final value in items)
                    if (value is Map<String, dynamic>)
                      Card(
                          child: Column(children: [
                        ListTile(
                            title: Text(value['display_name'] as String? ?? ''),
                            subtitle: Text('@${value['username']}')),
                        Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 16),
                            child: Align(
                                alignment: Alignment.centerLeft,
                                child: Text(
                                    'Permissions: ${(value['permissions'] as List<dynamic>? ?? []).map((v) => labels[v] ?? v).join(', ')}'))),
                        SwitchListTile(
                            title: const Text('Active account'),
                            value: value['is_active'] == true,
                            onChanged: (v) => _active(value, v)),
                        Wrap(alignment: WrapAlignment.end, children: [
                          TextButton.icon(
                              onPressed: () => _permissions(value),
                              icon: const Icon(Icons.tune),
                              label: const Text('Permissions')),
                          TextButton.icon(
                              onPressed: () => _reset(value),
                              icon: const Icon(Icons.password),
                              label: const Text('Reset password'))
                        ]),
                      ])),
                ])),
      );
}

class CustomerAdminScreen extends StatefulWidget {
  const CustomerAdminScreen({super.key, required this.api});
  final ApiClient api;
  @override
  State<CustomerAdminScreen> createState() => _CustomerAdminScreenState();
}

class _CustomerAdminScreenState extends State<CustomerAdminScreen> {
  List<dynamic> items = [];
  bool loading = true;
  String? error;
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final data = await widget.api.adminCustomers();
      if (mounted)
        setState(() {
          items = data;
          loading = false;
          error = null;
        });
    } on ApiException catch (e) {
      if (mounted)
        setState(() {
          error = e.message;
          loading = false;
        });
    }
  }

  Future<void> _add() async {
    final name = TextEditingController();
    final ok = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
              title: const Text('New customer'),
              content: TextField(
                  controller: name,
                  decoration:
                      const InputDecoration(labelText: 'Customer name')),
              actions: [
                TextButton(
                    onPressed: () => Navigator.pop(c, false),
                    child: const Text('Cancel')),
                FilledButton(
                    onPressed: () => Navigator.pop(c, true),
                    child: const Text('Add'))
              ],
            ));
    if (ok == true) {
      try {
        await widget.api.createCustomer(name.text.trim());
        await _load();
      } on ApiException catch (e) {
        if (mounted) setState(() => error = e.message);
      }
    }
    name.dispose();
  }

  Future<void> _toggle(Map<String, dynamic> item, bool value) async {
    try {
      await widget.api
          .updateCustomer(item['id'] as String, {'is_active': value});
      await _load();
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Customer')),
        floatingActionButton: FloatingActionButton.extended(
            onPressed: _add,
            icon: const Icon(Icons.add),
            label: const Text('Add customer')),
        body: loading
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(padding: const EdgeInsets.all(16), children: [
                  if (error != null) Text(error!),
                  for (final value in items)
                    if (value is Map<String, dynamic>)
                      Card(
                          child: Column(children: [
                        SwitchListTile(
                            title: Text(value['name'] as String? ?? ''),
                            subtitle: Text(value['is_active'] == true
                                ? 'Active'
                                : 'Inactive'),
                            value: value['is_active'] == true,
                            onChanged: (v) => _toggle(value, v)),
                        Align(
                            alignment: Alignment.centerRight,
                            child: TextButton.icon(
                                onPressed: () => Navigator.push(
                                    context,
                                    MaterialPageRoute<void>(
                                        builder: (_) => CustomerSitesScreen(
                                            api: widget.api, customer: value))),
                                icon: const Icon(Icons.currency_rupee),
                                label: const Text('Sites and rates'))),
                      ])),
                ])),
      );
}

class CustomerRatesScreen extends StatefulWidget {
  const CustomerRatesScreen(
      {super.key,
      required this.api,
      required this.customer,
      required this.site});
  final ApiClient api;
  final Map<String, dynamic> customer;
  final Map<String, dynamic> site;
  @override
  State<CustomerRatesScreen> createState() => _CustomerRatesScreenState();
}

class _CustomerRatesScreenState extends State<CustomerRatesScreen> {
  List<dynamic> rates = [];
  bool loading = true;
  String? error;
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final data = await widget.api.siteRates(
          widget.customer['id'] as String, widget.site['id'] as String);
      if (mounted)
        setState(() {
          rates = data;
          loading = false;
          error = null;
        });
    } on ApiException catch (e) {
      if (mounted)
        setState(() {
          error = e.message;
          loading = false;
        });
    }
  }

  Future<void> _add() async {
    final amount = TextEditingController();
    var size = '4_inch';
    var date = DateTime.now();
    final ok = await showDialog<bool>(
        context: context,
        builder: (dialogContext) => StatefulBuilder(
            builder: (context, refresh) => AlertDialog(
                  title: const Text('Add rate'),
                  content: Column(mainAxisSize: MainAxisSize.min, children: [
                    DropdownButtonFormField<String>(
                      initialValue: size,
                      decoration:
                          const InputDecoration(labelText: 'Brick size'),
                      items: const [
                        DropdownMenuItem(
                            value: '4_inch', child: Text('4-inch')),
                        DropdownMenuItem(value: '6_inch', child: Text('6-inch'))
                      ],
                      onChanged: (value) {
                        if (value != null) refresh(() => size = value);
                      },
                    ),
                    TextField(
                        controller: amount,
                        keyboardType: const TextInputType.numberWithOptions(
                            decimal: true),
                        decoration: const InputDecoration(
                            labelText: 'Rate per 1,000 bricks (₹)')),
                    const SizedBox(height: 8),
                    Row(children: [
                      Expanded(
                          child: Text(
                              'Effective date: ${date.day}/${date.month}/${date.year}')),
                      TextButton(
                          onPressed: () async {
                            final picked = await showDatePicker(
                                context: context,
                                initialDate: date,
                                firstDate: DateTime(2020),
                                lastDate: DateTime(2100));
                            if (picked != null) refresh(() => date = picked);
                          },
                          child: const Text('Change')),
                    ]),
                  ]),
                  actions: [
                    TextButton(
                        onPressed: () => Navigator.pop(dialogContext, false),
                        child: const Text('Cancel')),
                    FilledButton(
                        onPressed: () => Navigator.pop(dialogContext, true),
                        child: const Text('Save')),
                  ],
                )));
    if (ok == true) {
      final parsed = double.tryParse(normalizedNumber(amount.text));
      if (parsed == null || parsed < 0) {
        if (mounted) setState(() => error = 'Enter a valid rate.');
      } else {
        try {
          await widget.api.createSiteRate(
              widget.customer['id'] as String, widget.site['id'] as String, {
            'brick_size': size,
            'rate_per_1000': parsed.toStringAsFixed(2),
            'effective_from':
                '${date.year.toString().padLeft(4, '0')}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}',
          });
          await _load();
        } on ApiException catch (e) {
          if (mounted) setState(() => error = e.message);
        }
      }
    }
    amount.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
            title: Text(
                '${widget.customer['name']} — ${widget.site['name']} — Rates')),
        floatingActionButton: FloatingActionButton.extended(
            onPressed: _add,
            icon: const Icon(Icons.add),
            label: const Text('New rate')),
        body: loading
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(padding: const EdgeInsets.all(16), children: [
                  const Text(
                      'Rates are per 1,000 bricks. New rates use an effective date; historical rates are retained.'),
                  if (error != null)
                    Padding(
                        padding: const EdgeInsets.symmetric(vertical: 8),
                        child: Text(error!,
                            style: TextStyle(
                                color: Theme.of(context).colorScheme.error))),
                  if (rates.isEmpty)
                    const Padding(
                        padding: EdgeInsets.only(top: 16),
                        child: Text('No rates yet.')),
                  for (final value in rates)
                    if (value is Map<String, dynamic>)
                      Card(
                          child: ListTile(
                        title: Text(value['brick_size'] == '4_inch'
                            ? '4-inch'
                            : '6-inch'),
                        subtitle:
                            Text('Effective date: ${value['effective_from']}'),
                        trailing: Text('₹${value['rate_per_1000']}',
                            style:
                                const TextStyle(fontWeight: FontWeight.bold)),
                      )),
                ])),
      );
}

class SubmissionReviewScreen extends StatefulWidget {
  const SubmissionReviewScreen({super.key, required this.api});
  final ApiClient api;
  @override
  State<SubmissionReviewScreen> createState() => _SubmissionReviewScreenState();
}

class _SubmissionReviewScreenState extends State<SubmissionReviewScreen> {
  List<dynamic> production = [];
  List<dynamic> sales = [];
  List<dynamic> payments = [];
  bool loading = true;
  String? error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    if (mounted)
      setState(() {
        loading = true;
        error = null;
      });
    try {
      final results = await Future.wait([
        widget.api.adminProduction(),
        widget.api.adminSales(),
        widget.api.adminWorkerPayments(),
      ]);
      if (mounted) {
        setState(() {
          production = results[0];
          sales = results[1];
          payments = results[2];
          loading = false;
        });
      }
    } on ApiException catch (e) {
      if (mounted)
        setState(() {
          error = e.message;
          loading = false;
        });
    }
  }

  Future<void> _showPhoto(String photoId) async {
    try {
      final photo = await widget.api.downloadPhoto(photoId);
      final bytes = photo['bytes'] as Uint8List;
      final mimeType = photo['mime_type'] as String;
      if (!mounted) return;
      final extension = mimeType.contains('png')
          ? 'png'
          : mimeType.contains('webp')
              ? 'webp'
              : 'jpg';
      await showDialog<void>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Entry photo'),
          content: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 520, maxHeight: 520),
            child: Image.memory(bytes, fit: BoxFit.contain),
          ),
          actions: [
            TextButton.icon(
              onPressed: () async {
                await Share.shareXFiles(
                  [
                    XFile.fromData(
                      bytes,
                      mimeType: mimeType,
                      name: 'red-bricks-photo.$extension',
                    ),
                  ],
                  text: 'Red Bricks Entry photo',
                );
              },
              icon: const Icon(Icons.share_outlined),
              label: const Text('WhatsApp / Share'),
            ),
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('Close'),
            ),
          ],
        ),
      );
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> _decide(
      String type, Map<String, dynamic> item, String status) async {
    final reason = TextEditingController();
    final accepted = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text(status == 'approved' ? 'Approve entry' : 'Reject entry'),
        content: TextField(
          controller: reason,
          minLines: 2,
          maxLines: 4,
          decoration: const InputDecoration(
              labelText: 'Reason / review note (required)'),
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('Cancel')),
          FilledButton(
              onPressed: () => Navigator.pop(dialogContext, true),
              child: const Text('Confirm')),
        ],
      ),
    );
    if (accepted == true) {
      if (reason.text.trim().length < 3) {
        if (mounted)
          setState(() => error = 'Enter a reason of at least 3 characters.');
      } else {
        try {
          await widget.api.decideReview(
              type, item['id'] as String, status, reason.text.trim());
          await _load();
        } on ApiException catch (e) {
          if (mounted) setState(() => error = e.message);
        }
      }
    }
    reason.dispose();
  }

  Future<void> _correct(String type, Map<String, dynamic> item) async {
    final labels = switch (type) {
      'production' => <String, String>{
          'challan_number': 'Challan number',
          'worker_name': 'Worker name',
          'quantity_bricks': 'Brick quantity',
          'cage_count': 'Cage count',
          'kiln_number': 'Kiln number',
        },
      'sales' => <String, String>{
          'challan_number': 'Challan number',
          'vehicle_number': 'Vehicle number',
          'quantity_4_inch': '4-inch Brick quantity',
          'kiln_4_inch': '4-inch Kiln number',
          'quantity_6_inch': '6-inch Brick quantity',
          'kiln_6_inch': '6-inch Kiln number',
        },
      _ => <String, String>{
          'worker_name': 'Worker name',
          'amount': 'Amount',
          'payment_info': 'Payment information / notes',
        },
    };
    final controllers = <String, TextEditingController>{
      for (final key in labels.keys)
        key: TextEditingController(text: item[key]?.toString() ?? ''),
    };
    final reason = TextEditingController();
    final accepted = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Correct entry'),
        content: SizedBox(
          width: 440,
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                for (final entry in labels.entries)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: TextField(
                      controller: controllers[entry.key],
                      keyboardType: {
                        'quantity_bricks',
                        'cage_count',
                        'quantity_4_inch',
                        'quantity_6_inch',
                      }.contains(entry.key)
                          ? TextInputType.number
                          : entry.key == 'amount'
                              ? const TextInputType.numberWithOptions(
                                  decimal: true)
                              : TextInputType.text,
                      decoration: InputDecoration(labelText: entry.value),
                    ),
                  ),
                TextField(
                  controller: reason,
                  minLines: 2,
                  maxLines: 4,
                  decoration: const InputDecoration(
                    labelText: 'Reason for correction (required)',
                  ),
                ),
              ],
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Save correction'),
          ),
        ],
      ),
    );

    if (accepted == true) {
      final changes = <String, dynamic>{};
      var valid = reason.text.trim().length >= 3;
      const integerFields = {
        'quantity_bricks',
        'cage_count',
        'quantity_4_inch',
        'quantity_6_inch',
      };
      for (final entry in controllers.entries) {
        final value = entry.value.text.trim();
        if (integerFields.contains(entry.key)) {
          final parsed = int.tryParse(value);
          if (parsed == null || parsed < 0) {
            valid = false;
          } else {
            changes[entry.key] = parsed;
          }
        } else if (entry.key == 'payment_info') {
          changes[entry.key] = value.isEmpty ? null : value;
        } else {
          changes[entry.key] = value;
        }
      }
      if (!valid) {
        if (mounted) {
          setState(() => error =
              'Enter valid values and a reason of at least 3 characters.');
        }
      } else {
        try {
          await widget.api.correctSubmission(
            type,
            item['id'] as String,
            changes,
            reason.text.trim(),
          );
          await _load();
        } on ApiException catch (e) {
          if (mounted) setState(() => error = e.message);
        }
      }
    }
    for (final controller in controllers.values) {
      controller.dispose();
    }
    reason.dispose();
  }

  Future<void> _history(String type, Map<String, dynamic> item) async {
    try {
      final entries =
          await widget.api.reviewHistory(type, item['id'] as String);
      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Review history'),
          content: SizedBox(
            width: 420,
            child: entries.isEmpty
                ? const Text('No administrator reviews yet.')
                : ListView(
                    shrinkWrap: true,
                    children: entries
                        .map((entry) => ListTile(
                              title: Text('${entry['action']}'),
                              subtitle: Text(
                                  '${entry['reason']}\n${entry['created_at']}'),
                            ))
                        .toList(),
                  ),
          ),
          actions: [
            TextButton(
                onPressed: () => Navigator.pop(dialogContext),
                child: const Text('Close'))
          ],
        ),
      );
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  String _statusLabel(dynamic status) => switch (status) {
        'approved' => 'Approved',
        'rejected' => 'Rejected',
        _ => 'Pending',
      };

  Widget _section(
          String type,
          String title,
          List<dynamic> values,
          String Function(Map<String, dynamic>) heading,
          String Function(Map<String, dynamic>) detail) =>
      Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 20),
          Text(title,
              style:
                  const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          if (values.isEmpty)
            const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Text('No entries yet.')),
          for (final value in values)
            if (value is Map<String, dynamic>)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(heading(value),
                            style:
                                const TextStyle(fontWeight: FontWeight.w600)),
                        const SizedBox(height: 4),
                        Text(detail(value)),
                        const SizedBox(height: 8),
                        Row(children: [
                          Chip(
                              label: Text(
                                  'Review: ${_statusLabel(value['review_status'])}')),
                          const Spacer(),
                          IconButton(
                            tooltip: 'History',
                            onPressed: () => _history(type, value),
                            icon: const Icon(Icons.history),
                          ),
                        ]),
                        if ((value['review_note'] as String?)?.isNotEmpty ==
                            true)
                          Text('Notes: ${value['review_note']}'),
                        Wrap(spacing: 8, children: [
                          if (value['photo_id'] is String)
                            OutlinedButton.icon(
                              onPressed: () =>
                                  _showPhoto(value['photo_id'] as String),
                              icon: const Icon(Icons.photo_outlined),
                              label: const Text('Photo / Share'),
                            ),
                          OutlinedButton.icon(
                            onPressed: () => _correct(type, value),
                            icon: const Icon(Icons.edit_outlined),
                            label: const Text('Correction'),
                          ),
                          OutlinedButton.icon(
                            onPressed: () => _decide(type, value, 'approved'),
                            icon: const Icon(Icons.check),
                            label: const Text('Approved'),
                          ),
                          OutlinedButton.icon(
                            onPressed: () => _decide(type, value, 'rejected'),
                            icon: const Icon(Icons.close),
                            label: const Text('Reject'),
                          ),
                        ]),
                      ]),
                ),
              ),
        ],
      );

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Review entries')),
        body: loading
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(padding: const EdgeInsets.all(16), children: [
                  const Text(
                      'Every review and correction records a reason. The audit history preserves before and after values. Corrected entries need review again.'),
                  if (error != null)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 12),
                      child: Text(error!,
                          style: TextStyle(
                              color: Theme.of(context).colorScheme.error)),
                    ),
                  _section(
                      'production',
                      'Production entries',
                      production,
                      (v) =>
                          'Challan: ${v['challan_number']} • ${v['production_date']}',
                      (v) =>
                          '${v['worker_name']} • ${v['brick_size']} • ${v['quantity_bricks']} bricks • Cages: ${v['cage_count']} • Kiln: ${v['kiln_number']}'),
                  _section(
                      'sales',
                      'Sales entries',
                      sales,
                      (v) =>
                          'Challan: ${v['challan_number']} • ${v['sale_date']}',
                      (v) =>
                          'Site: ${v['site_name_snapshot'] ?? 'Legacy / unspecified'} • Vehicle: ${v['vehicle_number']} • 4-inch: ${v['quantity_4_inch']} • 6-inch: ${v['quantity_6_inch']}'),
                  _section(
                      'worker_payment',
                      'Worker payment entries',
                      payments,
                      (v) => '${v['worker_name']} • ${v['payment_date']}',
                      (v) =>
                          '${v['payment_type']} • ₹${v['amount']} • ${v['payment_info'] ?? ''}'),
                ]),
              ),
      );
}

class SyncAdminScreen extends StatefulWidget {
  const SyncAdminScreen({super.key, required this.api});
  final ApiClient api;
  @override
  State<SyncAdminScreen> createState() => _SyncAdminScreenState();
}

class _SyncAdminScreenState extends State<SyncAdminScreen> {
  List<dynamic> items = [];
  bool loading = true;
  String? error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final data = await widget.api.syncJobs();
      if (mounted)
        setState(() {
          items = data;
          loading = false;
          error = null;
        });
    } on ApiException catch (e) {
      if (mounted)
        setState(() {
          error = e.message;
          loading = false;
        });
    }
  }

  Future<void> _retry(String id) async {
    try {
      await widget.api.retrySyncJob(id);
      await _load();
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> _resolve(String id) async {
    final reason = TextEditingController();
    final range = TextEditingController();
    var action = 'mark_synced';
    var verifiedNoRemoteRow = false;
    final accepted = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, updateDialog) => AlertDialog(
          title: const Text('Resolve sync review'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                DropdownButtonFormField<String>(
                  initialValue: action,
                  decoration: const InputDecoration(labelText: 'Resolution'),
                  items: const [
                    DropdownMenuItem(
                      value: 'mark_synced',
                      child: Text('Entry found in Sheet'),
                    ),
                    DropdownMenuItem(
                      value: 'retry',
                      child: Text('Entry absent from Sheet — resend'),
                    ),
                  ],
                  onChanged: (value) => updateDialog(() {
                    action = value ?? action;
                    verifiedNoRemoteRow = false;
                  }),
                ),
                if (action == 'mark_synced') ...[
                  const SizedBox(height: 12),
                  TextField(
                    controller: range,
                    decoration: const InputDecoration(
                      labelText: 'Spreadsheet range (for example A12:K12)',
                    ),
                  ),
                ] else
                  CheckboxListTile(
                    contentPadding: EdgeInsets.zero,
                    value: verifiedNoRemoteRow,
                    onChanged: (value) => updateDialog(
                      () => verifiedNoRemoteRow = value ?? false,
                    ),
                    title: const Text(
                      'I checked the Sheet and this entry is absent.',
                    ),
                  ),
                const SizedBox(height: 12),
                TextField(
                  controller: reason,
                  minLines: 2,
                  maxLines: 4,
                  decoration: const InputDecoration(
                    labelText: 'Review reason (required)',
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                if (reason.text.trim().length < 3 ||
                    (action == 'mark_synced' && range.text.trim().isEmpty) ||
                    (action == 'retry' && !verifiedNoRemoteRow)) {
                  return;
                }
                Navigator.pop(dialogContext, true);
              },
              child: const Text('Save resolution'),
            ),
          ],
        ),
      ),
    );
    if (accepted == true) {
      try {
        await widget.api.resolveSyncJob(
          id,
          action: action,
          reason: reason.text.trim(),
          spreadsheetRow: action == 'mark_synced' ? range.text.trim() : null,
          verifiedNoRemoteRow: verifiedNoRemoteRow,
        );
        await _load();
      } on ApiException catch (e) {
        if (mounted) setState(() => error = e.message);
      }
    }
    reason.dispose();
    range.dispose();
  }

  String _statusLabel(dynamic status) => switch (status) {
        'pending' => 'Pending',
        'processing' => 'Processing',
        'synced' => 'Synced',
        'failed' => 'Failed',
        'manual_review' => 'Manual review required',
        _ => '$status',
      };

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Spreadsheet sync')),
        body: loading
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(padding: const EdgeInsets.all(16), children: [
                  const Text(
                      'When configured, sync sends one pending entry every 5 minutes. Entries remain pending until sync completes.'),
                  const SizedBox(height: 8),
                  const Text(
                      'Manual review means the Sheet result is uncertain or the correction method needs approval. Check the Sheet before resending.'),
                  if (error != null)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      child: Text(error!,
                          style: TextStyle(
                              color: Theme.of(context).colorScheme.error)),
                    ),
                  if (items.isEmpty)
                    const Padding(
                      padding: EdgeInsets.only(top: 20),
                      child: Text('No sync entries yet.'),
                    ),
                  for (final value in items)
                    if (value is Map<String, dynamic>)
                      Card(
                        child: ListTile(
                          title: Text(
                              '${value['submission_type']} • ${_statusLabel(value['status'])}'),
                          subtitle: Text(
                            'Attempts: ${value['attempt_count']}'
                            '${value['spreadsheet_row'] == null ? '' : '\nSheet range: ${value['spreadsheet_row']}'}'
                            '${value['last_error'] == null ? '' : '\n${value['last_error']}'}',
                          ),
                          trailing: value['status'] == 'failed'
                              ? IconButton(
                                  tooltip: 'Retry',
                                  onPressed: () =>
                                      _retry(value['id'] as String),
                                  icon: const Icon(Icons.refresh),
                                )
                              : value['status'] == 'manual_review'
                                  ? IconButton(
                                      tooltip: 'Resolve review',
                                      onPressed: () =>
                                          _resolve(value['id'] as String),
                                      icon:
                                          const Icon(Icons.fact_check_outlined),
                                    )
                                  : null,
                        ),
                      ),
                ]),
              ),
      );
}

class PhotoAttachmentField extends StatefulWidget {
  const PhotoAttachmentField({
    super.key,
    required this.value,
    required this.onChanged,
  });

  final Uint8List? value;
  final ValueChanged<Uint8List?> onChanged;

  @override
  State<PhotoAttachmentField> createState() => _PhotoAttachmentFieldState();
}

class _PhotoAttachmentFieldState extends State<PhotoAttachmentField> {
  bool busy = false;
  String? error;

  Future<void> _pick(ImageSource source) async {
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final picked = await ImagePicker().pickImage(source: source);
      if (picked == null) return;
      final original = await picked.readAsBytes();
      final decoded = img.decodeImage(original);
      if (decoded == null) {
        setState(
            () => error = 'Could not read the photo. Choose another photo.');
        return;
      }
      final longestSide =
          decoded.width > decoded.height ? decoded.width : decoded.height;
      final resized = longestSide > 1600
          ? img.copyResize(
              decoded,
              width: (decoded.width * 1600 / longestSide).round(),
              height: (decoded.height * 1600 / longestSide).round(),
            )
          : decoded;
      final compressed =
          Uint8List.fromList(img.encodeJpg(resized, quality: 82));
      if (compressed.length > 3000000) {
        setState(() => error = 'Photo exceeds 3 MB. Choose a smaller photo.');
        return;
      }
      widget.onChanged(compressed);
    } catch (_) {
      if (mounted)
        setState(() => error = 'Could not select the photo. Try again.');
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Photo (required)',
                style: TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 8),
            if (widget.value != null)
              Row(
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(8),
                    child: Image.memory(
                      widget.value!,
                      width: 112,
                      height: 88,
                      fit: BoxFit.cover,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                      child: Text(
                          'Photo ready • ${(widget.value!.length / 1024).toStringAsFixed(0)} KB')),
                  IconButton(
                    tooltip: 'Remove photo',
                    onPressed: busy ? null : () => widget.onChanged(null),
                    icon: const Icon(Icons.delete_outline),
                  ),
                ],
              )
            else
              const Text('Attach a photo before submitting.'),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              children: [
                OutlinedButton.icon(
                  onPressed: busy ? null : () => _pick(ImageSource.camera),
                  icon: const Icon(Icons.photo_camera_outlined),
                  label: const Text('Camera'),
                ),
                OutlinedButton.icon(
                  onPressed: busy ? null : () => _pick(ImageSource.gallery),
                  icon: const Icon(Icons.photo_library_outlined),
                  label: const Text('Gallery'),
                ),
              ],
            ),
            if (busy) const LinearProgressIndicator(),
            if (error != null)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(error!,
                    style:
                        TextStyle(color: Theme.of(context).colorScheme.error)),
              ),
          ],
        ),
      );
}

abstract class SubmissionForm<T extends StatefulWidget> extends State<T> {
  bool busy = false;
  String? message;
  bool success = false;
  bool queuedOffline = false;
  // Keep the key for the lifetime of an in-progress form. If the server accepts
  // a request but the response is lost, retrying this form must be idempotent.
  String submissionKey = const Uuid().v4();

  Future<void> send(Future<Map<String, dynamic>> Function() action) async {
    setState(() {
      busy = true;
      message = null;
      success = false;
      queuedOffline = false;
    });
    try {
      final result = await action();
      setState(() {
        success = true;
        queuedOffline = result['queued_offline'] == true;
        message = queuedOffline
            ? 'No connection. Entry saved on this device; it will be sent when you next sign in with a connection.'
            : 'Entry saved successfully.';
        submissionKey = const Uuid().v4();
      });
    } on ApiException catch (e) {
      setState(() {
        message = e.message;
        success = false;
        queuedOffline = false;
      });
    } catch (_) {
      setState(() {
        message = 'Could not save the entry. Try again.';
      });
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Widget statusMessage() => message == null
      ? const SizedBox.shrink()
      : Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Text(message!,
              style: TextStyle(
                  color: queuedOffline
                      ? Colors.orange.shade800
                      : success
                          ? Colors.green.shade700
                          : Colors.red.shade700)),
        );

  Widget field(TextEditingController controller, String label,
          {TextInputType keyboard = TextInputType.text,
          bool required = true}) =>
      Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: TextField(
          controller: controller,
          keyboardType: keyboard,
          decoration: InputDecoration(
              labelText: label,
              suffixText: required ? '*' : null,
              helperText: keyboard == TextInputType.text
                  ? 'Enter in English or Marathi'
                  : null),
        ),
      );

  Widget choice(TextEditingController controller, String label,
          Map<String, String> options) =>
      Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: DropdownButtonFormField<String>(
          key: ValueKey(label),
          isExpanded: true,
          initialValue: controller.text.isEmpty ? null : controller.text,
          decoration: InputDecoration(labelText: label, suffixText: '*'),
          items: options.entries
              .map((entry) => DropdownMenuItem(
                    value: entry.key,
                    child: Text(
                        entry.key == entry.value
                            ? entry.value
                            : '${entry.value} / ${entry.key}',
                        overflow: TextOverflow.ellipsis),
                  ))
              .toList(),
          onChanged: busy
              ? null
              : (value) => setState(() => controller.text = value ?? ''),
        ),
      );

  Widget dateField(DateTime value, ValueChanged<DateTime> onChanged) => Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: OutlinedButton.icon(
          onPressed: busy
              ? null
              : () async {
                  final picked = await showDatePicker(
                    context: context,
                    initialDate: value,
                    firstDate: DateTime(2020),
                    lastDate: DateTime(2100),
                    helpText: 'Choose a date',
                  );
                  if (picked != null) onChanged(picked);
                },
          icon: const Icon(Icons.calendar_today_outlined),
          label: Text(
              'Date: ${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}'),
        ),
      );

  String dateValue(DateTime value) =>
      '${value.year.toString().padLeft(4, '0')}-${value.month.toString().padLeft(2, '0')}-${value.day.toString().padLeft(2, '0')}';

  Widget submitButton() => SizedBox(
        width: double.infinity,
        child: FilledButton.icon(
          onPressed: busy ? null : submit,
          icon: busy
              ? const SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.save_outlined),
          label: Text(busy ? 'Saving...' : 'Save entry'),
        ),
      );

  Future<void> submit();
}

class ProductionForm extends StatefulWidget {
  const ProductionForm({super.key, required this.api});
  final ApiClient api;
  @override
  State<ProductionForm> createState() => _ProductionFormState();
}

class _ProductionFormState extends SubmissionForm<ProductionForm> {
  final challan = TextEditingController();
  final worker = TextEditingController();
  final quantity = TextEditingController();
  final cages = TextEditingController();
  final kiln = TextEditingController();
  String size = '4_inch';
  DateTime productionDate = DateTime.now();
  Uint8List? photoBytes;

  @override
  void dispose() {
    challan.dispose();
    worker.dispose();
    quantity.dispose();
    cages.dispose();
    kiln.dispose();
    super.dispose();
  }

  @override
  Future<void> submit() async {
    if ([challan, worker, quantity, cages, kiln]
        .any((c) => c.text.trim().isEmpty)) {
      setState(() => message = 'Complete all required fields.');
      return;
    }
    final q = int.tryParse(normalizedNumber(quantity.text)),
        cageCount = int.tryParse(normalizedNumber(cages.text));
    if (q == null || q < 0 || cageCount == null || cageCount < 0) {
      setState(() => message = 'Enter a valid quantity and cage count.');
      return;
    }
    if (photoBytes == null) {
      setState(() => message = 'Attach a production photo.');
      return;
    }
    await send(() async {
      final photo = await widget.api
          .uploadPhoto('production', submissionKey, photoBytes!);
      return widget.api.submit('/api/v1/production', {
        'idempotency_key': submissionKey,
        'challan_number': challan.text.trim(),
        'production_date': dateValue(productionDate),
        'worker_name': worker.text.trim(),
        'brick_size': size,
        'quantity_bricks': q,
        'cage_count': cageCount,
        'kiln_number': kiln.text.trim(),
        'photo_id': photo['id'],
      });
    });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Production')),
        body: ListView(padding: const EdgeInsets.all(20), children: [
          statusMessage(),
          field(challan, 'Challan number'),
          dateField(productionDate, (v) => setState(() => productionDate = v)),
          choice(worker, 'Worker', productionWorkers),
          DropdownButtonFormField<String>(
            initialValue: size,
            decoration: const InputDecoration(labelText: 'Brick size'),
            items: const [
              DropdownMenuItem(value: '4_inch', child: Text('4-inch')),
              DropdownMenuItem(value: '6_inch', child: Text('6-inch'))
            ],
            onChanged: (v) => setState(() => size = v ?? size),
          ),
          const SizedBox(height: 14),
          field(quantity,
              '${size == '4_inch' ? '4-inch' : '6-inch'} brick quantity',
              keyboard: TextInputType.number),
          field(cages, '${size == '4_inch' ? '4-inch' : '6-inch'} cage count',
              keyboard: TextInputType.number),
          choice(kiln, 'Kiln number', productionKilns),
          PhotoAttachmentField(
            value: photoBytes,
            onChanged: (value) => setState(() {
              photoBytes = value;
              submissionKey = const Uuid().v4();
            }),
          ),
          submitButton(),
        ]),
      );
}

class PaymentForm extends StatefulWidget {
  const PaymentForm({super.key, required this.api});
  final ApiClient api;
  @override
  State<PaymentForm> createState() => _PaymentFormState();
}

class _PaymentFormState extends SubmissionForm<PaymentForm> {
  final worker = TextEditingController();
  final amount = TextEditingController();
  final info = TextEditingController();
  String type = 'advance';
  DateTime paymentDate = DateTime.now();

  @override
  void dispose() {
    worker.dispose();
    amount.dispose();
    info.dispose();
    super.dispose();
  }

  @override
  Future<void> submit() async {
    final value = num.tryParse(normalizedNumber(amount.text));
    if (worker.text.trim().isEmpty || value == null || value <= 0) {
      setState(() => message = 'Enter a worker name and valid amount.');
      return;
    }
    await send(() => widget.api.submit('/api/v1/worker-payments', {
          'idempotency_key': submissionKey,
          'payment_date': dateValue(paymentDate),
          'worker_name': worker.text.trim(),
          'payment_type': type,
          'amount': value.toStringAsFixed(2),
          'payment_info': info.text.trim().isEmpty ? null : info.text.trim(),
        }));
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Worker payments')),
        body: ListView(padding: const EdgeInsets.all(20), children: [
          statusMessage(),
          dateField(paymentDate, (v) => setState(() => paymentDate = v)),
          choice(worker, 'Worker', paymentWorkers),
          DropdownButtonFormField<String>(
            initialValue: type,
            decoration: const InputDecoration(labelText: 'Payment type'),
            items: const [
              DropdownMenuItem(value: 'advance', child: Text('Advance')),
              DropdownMenuItem(
                  value: 'weekly_salary', child: Text('Weekly salary'))
            ],
            onChanged: (v) => setState(() => type = v ?? type),
          ),
          const SizedBox(height: 14),
          field(amount,
              type == 'advance' ? 'Advance amount (₹)' : 'Weekly salary (₹)',
              keyboard: const TextInputType.numberWithOptions(decimal: true)),
          field(info, 'Payment information / notes', required: false),
          submitButton(),
        ]),
      );
}

class SalesForm extends StatefulWidget {
  const SalesForm({super.key, required this.api});
  final ApiClient api;
  @override
  State<SalesForm> createState() => _SalesFormState();
}

class _SalesFormState extends SubmissionForm<SalesForm> {
  final challan = TextEditingController();
  final vehicle = TextEditingController();
  final qty4 = TextEditingController();
  final kiln4 = TextEditingController();
  final qty6 = TextEditingController();
  final kiln6 = TextEditingController();
  List<dynamic> customers = [];
  String? customerId;
  List<dynamic> sites = [];
  String? siteId;
  bool loadingSites = false;
  int siteRequest = 0;
  String size = '4_inch';
  bool additional4 = false;
  bool loadingCustomers = true;
  DateTime saleDate = DateTime.now();
  Uint8List? photoBytes;

  @override
  void initState() {
    super.initState();
    _loadCustomers();
  }

  Future<void> _loadCustomers() async {
    try {
      customers = await widget.api.activeCustomers();
      if (customers.isNotEmpty) {
        customerId = customers.first['id'] as String;
        await _loadSites(customerId!);
      }
    } on ApiException catch (e) {
      message = e.message;
    } finally {
      if (mounted) setState(() => loadingCustomers = false);
    }
  }

  Future<void> _loadSites(String id) async {
    final request = ++siteRequest;
    setState(() {
      loadingSites = true;
      sites = [];
      siteId = null;
      message = null;
    });
    try {
      final result = await widget.api.customerSites(id, activeOnly: true);
      if (!mounted || request != siteRequest) return;
      setState(() {
        sites = result;
        loadingSites = false;
      });
    } on ApiException catch (e) {
      if (mounted && request == siteRequest)
        setState(() {
          message = e.message;
          loadingSites = false;
        });
    }
  }

  @override
  void dispose() {
    challan.dispose();
    vehicle.dispose();
    qty4.dispose();
    kiln4.dispose();
    qty6.dispose();
    kiln6.dispose();
    super.dispose();
  }

  @override
  Future<void> submit() async {
    if (challan.text.trim().isEmpty ||
        vehicle.text.trim().isEmpty ||
        customerId == null ||
        siteId == null ||
        loadingSites) {
      setState(() =>
          message = 'Enter a challan and select a vehicle, customer and site.');
      return;
    }
    final q4 = size == '4_inch' || additional4
        ? int.tryParse(normalizedNumber(qty4.text))
        : 0;
    final q6 = size == '6_inch' ? int.tryParse(normalizedNumber(qty6.text)) : 0;
    if ((q4 == null || q4 < 0) || (q6 == null || q6 <= 0 && size == '6_inch')) {
      setState(() => message = 'Enter a valid brick quantity.');
      return;
    }
    if (size == '4_inch' && (q4 <= 0 || kiln4.text.trim().isEmpty)) {
      setState(() => message = 'Enter a 4-inch quantity and kiln number.');
      return;
    }
    if (size == '6_inch' && kiln6.text.trim().isEmpty) {
      setState(() => message = 'Enter a 6-inch kiln number.');
      return;
    }
    if (additional4 && (q4 <= 0 || kiln4.text.trim().isEmpty)) {
      setState(() =>
          message = 'Enter the additional 4-inch quantity and kiln number.');
      return;
    }
    if (photoBytes == null) {
      setState(() => message = 'Attach a sales photo.');
      return;
    }
    await send(() async {
      final photo =
          await widget.api.uploadPhoto('sales', submissionKey, photoBytes!);
      return widget.api.submit('/api/v1/sales', {
        'idempotency_key': submissionKey,
        'challan_number': challan.text.trim(),
        'sale_date': dateValue(saleDate),
        'vehicle_number': vehicle.text.trim(),
        'customer_id': customerId,
        'site_id': siteId,
        'brick_size': size,
        'has_additional_4_inch': size == '6_inch' ? additional4 : null,
        'quantity_4_inch': q4,
        'kiln_4_inch': q4 > 0 ? kiln4.text.trim() : null,
        'quantity_6_inch': q6,
        'kiln_6_inch': q6 > 0 ? kiln6.text.trim() : null,
        'photo_id': photo['id'],
      });
    });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Sales')),
        body: loadingCustomers
            ? const Center(child: CircularProgressIndicator())
            : ListView(padding: const EdgeInsets.all(20), children: [
                statusMessage(),
                if (customers.isEmpty)
                  const Text('No active customers. Contact your administrator.')
                else ...[
                  field(challan, 'Challan number'),
                  dateField(saleDate, (v) => setState(() => saleDate = v)),
                  choice(vehicle, 'Vehicle number', salesVehicles),
                  DropdownButtonFormField<String>(
                    initialValue: customerId,
                    decoration: const InputDecoration(labelText: 'Customer'),
                    items: customers
                        .map((c) => DropdownMenuItem<String>(
                            value: c['id'] as String,
                            child: Text(c['name'] as String)))
                        .toList(),
                    onChanged: busy
                        ? null
                        : (v) {
                            setState(() => customerId = v);
                            if (v != null) _loadSites(v);
                          },
                  ),
                  const SizedBox(height: 14),
                  if (loadingSites)
                    const LinearProgressIndicator()
                  else if (sites.isEmpty) ...[
                    const Text(
                        'No active sites. Ask an administrator to add a site and its rates.'),
                    TextButton(
                        onPressed: customerId == null
                            ? null
                            : () => _loadSites(customerId!),
                        child: const Text('Reload sites')),
                  ] else
                    DropdownButtonFormField<String>(
                      key: ValueKey('site-$customerId-$siteRequest'),
                      initialValue: siteId,
                      isExpanded: true,
                      decoration: const InputDecoration(
                          labelText: 'Site', suffixText: '*'),
                      items: sites
                          .map((site) => DropdownMenuItem<String>(
                              value: site['id'] as String,
                              child: Text(site['name'] as String)))
                          .toList(),
                      onChanged: busy
                          ? null
                          : (value) => setState(() => siteId = value),
                    ),
                  const SizedBox(height: 14),
                  DropdownButtonFormField<String>(
                    initialValue: size,
                    decoration:
                        const InputDecoration(labelText: 'Main brick size'),
                    items: const [
                      DropdownMenuItem(value: '4_inch', child: Text('4-inch')),
                      DropdownMenuItem(value: '6_inch', child: Text('6-inch'))
                    ],
                    onChanged: (v) => setState(() {
                      size = v ?? size;
                      additional4 = false;
                    }),
                  ),
                  const SizedBox(height: 14),
                  if (size == '4_inch') ...[
                    field(qty4, '4-inch Brick quantity',
                        keyboard: TextInputType.number),
                    choice(kiln4, '4-inch kiln number', salesKilns4),
                  ] else ...[
                    field(qty6, '6-inch Brick quantity',
                        keyboard: TextInputType.number),
                    choice(kiln6, '6-inch kiln number', salesKilns6),
                    SwitchListTile(
                      contentPadding: EdgeInsets.zero,
                      title: const Text('Additional 4-inch bricks?'),
                      value: additional4,
                      onChanged: (v) => setState(() => additional4 = v),
                    ),
                    if (additional4) ...[
                      field(qty4, '4-inch Brick quantity',
                          keyboard: TextInputType.number),
                      choice(kiln4, '4-inch kiln number', salesKilns4),
                    ],
                  ],
                  PhotoAttachmentField(
                    value: photoBytes,
                    onChanged: (value) => setState(() {
                      photoBytes = value;
                      submissionKey = const Uuid().v4();
                    }),
                  ),
                  submitButton(),
                ],
              ]),
      );
}

class CustomerSitesScreen extends StatefulWidget {
  const CustomerSitesScreen(
      {super.key, required this.api, required this.customer});
  final ApiClient api;
  final Map<String, dynamic> customer;
  @override
  State<CustomerSitesScreen> createState() => _CustomerSitesScreenState();
}

class _CustomerSitesScreenState extends State<CustomerSitesScreen> {
  List<dynamic> sites = [];
  bool loading = true;
  String? error;
  String get customerId => widget.customer['id'] as String;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final result = await widget.api.customerSites(customerId);
      if (mounted)
        setState(() {
          sites = result;
          loading = false;
          error = null;
        });
    } on ApiException catch (e) {
      if (mounted)
        setState(() {
          error = e.message;
          loading = false;
        });
    }
  }

  Future<void> _edit([Map<String, dynamic>? site]) async {
    final name = TextEditingController(text: site?['name'] as String? ?? '');
    final save = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
              title: Text(site == null ? 'Add site' : 'Rename site'),
              content: TextField(
                  controller: name,
                  decoration: const InputDecoration(
                      labelText: 'Site name',
                      helperText: 'Enter in English or Marathi')),
              actions: [
                TextButton(
                    onPressed: () => Navigator.pop(context, false),
                    child: const Text('Cancel')),
                FilledButton(
                    onPressed: () => Navigator.pop(context, true),
                    child: const Text('Save'))
              ],
            ));
    if (save == true) {
      try {
        if (site == null) {
          await widget.api.createSite(customerId, name.text.trim());
        } else {
          await widget.api.updateSite(
              customerId, site['id'] as String, {'name': name.text.trim()});
        }
        await _load();
      } on ApiException catch (e) {
        if (mounted) setState(() => error = e.message);
      }
    }
    name.dispose();
  }

  Future<void> _toggle(Map<String, dynamic> site, bool active) async {
    try {
      await widget.api
          .updateSite(customerId, site['id'] as String, {'is_active': active});
      await _load();
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text('${widget.customer['name']} — Sites')),
        floatingActionButton: FloatingActionButton.extended(
            onPressed: () => _edit(),
            icon: const Icon(Icons.add_location_alt_outlined),
            label: const Text('Add site')),
        body: loading
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(
                    padding: const EdgeInsets.fromLTRB(16, 16, 16, 100),
                    children: [
                      const Text(
                          'Set separate 4-inch and 6-inch rates for each site. Existing sales keep their original rates.'),
                      if (error != null) Text(error!),
                      if (sites.isEmpty)
                        const Text(
                            'No sites yet. Add the first site to enter its rates.'),
                      for (final item in sites)
                        if (item is Map<String, dynamic>)
                          Card(
                              child: Column(children: [
                            SwitchListTile(
                                title: Text(item['name'] as String),
                                subtitle: Text(item['is_active'] == true
                                    ? 'Active'
                                    : 'Inactive'),
                                value: item['is_active'] == true,
                                onChanged: (active) => _toggle(item, active)),
                            Row(
                                mainAxisAlignment: MainAxisAlignment.end,
                                children: [
                                  TextButton(
                                      onPressed: () => _edit(item),
                                      child: const Text('Rename')),
                                  TextButton(
                                      onPressed: () => Navigator.push(
                                          context,
                                          MaterialPageRoute<void>(
                                              builder: (_) =>
                                                  CustomerRatesScreen(
                                                      api: widget.api,
                                                      customer: widget.customer,
                                                      site: item))),
                                      child: const Text('Site rates')),
                                ]),
                          ])),
                    ])),
      );
}

class LinkGoogleScreen extends StatefulWidget {
  const LinkGoogleScreen({super.key, required this.api});
  final ApiClient api;
  @override
  State<LinkGoogleScreen> createState() => _LinkGoogleScreenState();
}

class _LinkGoogleScreenState extends State<LinkGoogleScreen> {
  final password = TextEditingController();
  bool busy = false;
  String? message;
  @override
  void dispose() {
    password.dispose();
    super.dispose();
  }

  Future<void> link() async {
    if (password.text.isEmpty) {
      setState(() => message = 'Enter your current employee password.');
      return;
    }
    setState(() {
      busy = true;
      message = null;
    });
    try {
      final token = await EmployeeGoogleLogin.token(widget.api);
      await widget.api.linkGoogle(token, password.text);
      password.clear();
      if (mounted)
        setState(() => message =
            'Google account linked. You can now sign in with Google.');
    } on ApiException catch (e) {
      if (mounted) setState(() => message = e.message);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Link Google account')),
        body: ListView(padding: const EdgeInsets.all(24), children: [
          const Text(
              'Link your Google account to this employee account. Your assigned permissions stay the same.'),
          TextField(
              controller: password,
              obscureText: true,
              decoration: const InputDecoration(
                  labelText: 'Current employee password')),
          FilledButton(
              onPressed: busy ? null : link,
              child: Text(busy ? 'Linking…' : 'Choose Google account')),
          if (message != null) Text(message!),
        ]),
      );
}
