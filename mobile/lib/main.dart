import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image/image.dart' as img;
import 'package:image_picker/image_picker.dart';
import 'package:share_plus/share_plus.dart';
import 'package:uuid/uuid.dart';

import 'core/api_client.dart';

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

  @override
  void initState() {
    super.initState();
    _restore();
  }

  Future<void> _restore() async {
    await api.restore();
    try {
      user = await api.me();
      await api.syncPendingSubmissions();
    } catch (_) {
      await api.clearSession();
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

  Future<void> _login() async {
    if (username.text.trim().isEmpty || password.text.isEmpty) {
      setState(() => error = 'वापरकर्तानाव आणि पासवर्ड भरा.');
      return;
    }
    setState(() { busy = true; error = null; });
    try {
      await widget.api.login(username.text.trim(), password.text);
      final profile = await widget.api.me();
      await widget.api.syncPendingSubmissions();
      widget.onSignedIn(profile);
    } on ApiException catch (e) {
      setState(() => error = e.statusCode == 401
          ? 'वापरकर्तानाव किंवा पासवर्ड चुकीचा आहे.'
          : e.message);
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
                    const Icon(Icons.grid_view_rounded, size: 54, color: Color(0xFF963B2F)),
                    const SizedBox(height: 12),
                    const Text('रेड ब्रिक्स', textAlign: TextAlign.center,
                        style: TextStyle(fontSize: 30, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 6),
                    Text('कर्मचारी लॉगिन', textAlign: TextAlign.center,
                        style: TextStyle(color: Theme.of(context).colorScheme.secondary)),
                    const SizedBox(height: 32),
                    TextField(
                      controller: username,
                      textInputAction: TextInputAction.next,
                      decoration: const InputDecoration(labelText: 'वापरकर्तानाव', prefixIcon: Icon(Icons.person_outline)),
                    ),
                    const SizedBox(height: 14),
                    TextField(
                      controller: password,
                      obscureText: obscure,
                      onSubmitted: (_) => busy ? null : _login(),
                      decoration: InputDecoration(
                        labelText: 'पासवर्ड',
                        prefixIcon: const Icon(Icons.lock_outline),
                        suffixIcon: IconButton(
                          onPressed: () => setState(() => obscure = !obscure),
                          icon: Icon(obscure ? Icons.visibility : Icons.visibility_off),
                        ),
                      ),
                    ),
                    if (error != null) ...[
                      const SizedBox(height: 12),
                      Text(error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
                    ],
                    const SizedBox(height: 22),
                    FilledButton(
                      onPressed: busy ? null : _login,
                      child: Padding(
                        padding: const EdgeInsets.symmetric(vertical: 13),
                        child: busy
                            ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                            : const Text('लॉगिन करा'),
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
  const HomeScreen({super.key, required this.api, required this.user, required this.onSignOut});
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
            : 'काही नोंदी अजून पाठवता आल्या नाहीत. इंटरनेट तपासून पुन्हा प्रयत्न करा.';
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
    final permissions = (widget.user['permissions'] as List<dynamic>? ?? []).cast<String>();
    final isAdmin = widget.user['is_admin'] == true;
    final modules = <({String title, String subtitle, IconData icon, Widget screen})>[];
    if (isAdmin || permissions.contains('production')) {
      modules.add((title: 'तयार मालाचे उत्पादन', subtitle: 'उत्पादन नोंदवा', icon: Icons.factory_outlined, screen: ProductionForm(api: widget.api)));
    }
    if (isAdmin || permissions.contains('sales')) {
      modules.add((title: 'विक्री', subtitle: 'विक्रीची नोंद करा', icon: Icons.local_shipping_outlined, screen: SalesForm(api: widget.api)));
    }
    if (isAdmin || permissions.contains('worker_payment')) {
      modules.add((title: 'आळेवाले पेमेंट', subtitle: 'कामगार पेमेंट नोंदवा', icon: Icons.payments_outlined, screen: PaymentForm(api: widget.api)));
    }
    return Scaffold(
      appBar: AppBar(
        title: const Text('रेड ब्रिक्स'),
        actions: [IconButton(tooltip: 'लॉगआउट', onPressed: widget.onSignOut, icon: const Icon(Icons.logout))],
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text('नमस्कार, ${widget.user['display_name'] ?? widget.user['username']}', style: const TextStyle(fontSize: 23, fontWeight: FontWeight.bold)),
          const SizedBox(height: 5),
          Text(isAdmin ? 'प्रशासक खाते' : 'कर्मचारी खाते', style: TextStyle(color: Theme.of(context).colorScheme.secondary)),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(children: [
                    Icon(pendingCount > 0 ? Icons.cloud_upload_outlined : Icons.cloud_done_outlined),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        queueLoading
                            ? 'प्रलंबित नोंदी तपासत आहे...'
                            : pendingCount > 0
                                ? 'प्रलंबित नोंदी: $pendingCount'
                                : 'सर्व नोंदी सिंक झाल्या आहेत',
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                    if (syncing || queueLoading)
                      const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)),
                  ]),
                  if (queueError != null) ...[
                    const SizedBox(height: 8),
                    Text(queueError!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
                  ],
                  if (pendingCount > 0) ...[
                    const SizedBox(height: 10),
                    Align(
                      alignment: Alignment.centerRight,
                      child: OutlinedButton.icon(
                        onPressed: syncing || queueLoading ? null : _syncPending,
                        icon: const Icon(Icons.sync),
                        label: const Text('आता सिंक करा'),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          const Text('काम निवडा', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
          const SizedBox(height: 12),
          if (modules.isEmpty)
            const Card(child: Padding(padding: EdgeInsets.all(18), child: Text('या खात्यासाठी कोणतेही फॉर्म परवानगी दिलेले नाहीत. प्रशासकाशी संपर्क साधा.'))),
          for (final module in modules)
            Card(
              clipBehavior: Clip.antiAlias,
              child: ListTile(
                contentPadding: const EdgeInsets.symmetric(horizontal: 18, vertical: 10),
                leading: CircleAvatar(child: Icon(module.icon)),
                title: Text(module.title, style: const TextStyle(fontWeight: FontWeight.w600)),
                subtitle: Text(module.subtitle),
                trailing: const Icon(Icons.chevron_right),
                onTap: () async {
                  await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => module.screen));
                  await _loadPendingCount();
                },
              ),
            ),
          if (isAdmin) ...[
            const SizedBox(height: 12),
            Card(child: ListTile(
              leading: const Icon(Icons.admin_panel_settings_outlined),
              title: const Text('प्रशासक सुविधा'),
              subtitle: const Text('कर्मचारी, ग्राहक आणि स्प्रेडशीट सिंक व्यवस्थापन'),
              onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => AdminHubScreen(api: widget.api))),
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
    appBar: AppBar(title: const Text('प्रशासक व्यवस्थापन')),
    body: ListView(padding: const EdgeInsets.all(16), children: [
      _tile(context, 'कर्मचारी व्यवस्थापन', EmployeeAdminScreen(api: api)),
      _tile(context, 'ग्राहक व्यवस्थापन', CustomerAdminScreen(api: api)),
      _tile(context, 'नोंद पुनरावलोकन', SubmissionReviewScreen(api: api)),
      _tile(context, 'स्प्रेडशीट सिंक', SyncAdminScreen(api: api)),
    ]),
  );
  Widget _tile(BuildContext context, String title, Widget page) => Card(child: ListTile(
    title: Text(title), trailing: const Icon(Icons.chevron_right),
    onTap: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => page)),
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
  static const labels = {'production': 'उत्पादन', 'sales': 'विक्री', 'worker_payment': 'कामगार पेमेंट'};
  @override
  void initState() { super.initState(); _load(); }
  Future<void> _load() async {
    try { final data = await widget.api.adminEmployees(); if (mounted) setState(() { items = data; loading = false; error = null; }); }
    on ApiException catch (e) { if (mounted) setState(() { error = e.message; loading = false; }); }
  }
  Future<void> _add() async {
    final u = TextEditingController(), n = TextEditingController(), p = TextEditingController();
    final selected = <String>{};
    const options = {'production': 'उत्पादन', 'sales': 'विक्री', 'worker_payment': 'कामगार पेमेंट'};
    final ok = await showDialog<bool>(context: context, builder: (dialogContext) =>
      StatefulBuilder(builder: (context, refresh) => AlertDialog(
        title: const Text('नवीन कर्मचारी'),
        content: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min, children: [
          TextField(controller: u, decoration: const InputDecoration(labelText: 'वापरकर्तानाव')),
          TextField(controller: n, decoration: const InputDecoration(labelText: 'कर्मचाऱ्याचे नाव')),
          TextField(controller: p, obscureText: true, decoration: const InputDecoration(labelText: 'तात्पुरता पासवर्ड (१६+ अक्षरे)')),
          const SizedBox(height: 12),
          const Align(alignment: Alignment.centerLeft, child: Text('फॉर्म परवानग्या', style: TextStyle(fontWeight: FontWeight.w600))),
          for (final entry in options.entries)
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(entry.value),
              value: selected.contains(entry.key),
              onChanged: (value) => refresh(() {
                if (value == true) { selected.add(entry.key); } else { selected.remove(entry.key); }
              }),
            ),
        ])),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('रद्द')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('जोडा')),
        ],
      )));
    if (ok == true) {
      if (u.text.trim().isEmpty || n.text.trim().isEmpty || p.text.length < 16) {
        if (mounted) setState(() => error = 'वापरकर्तानाव, नाव आणि किमान १६ अक्षरांचा पासवर्ड आवश्यक आहे.');
      } else {
        try {
          await widget.api.createEmployee({
            'username': u.text.trim(),
            'display_name': n.text.trim(),
            'temporary_password': p.text,
            'permissions': selected.toList(),
          });
          await _load();
        } on ApiException catch (e) { if (mounted) setState(() => error = e.message); }
      }
    }
    u.dispose(); n.dispose(); p.dispose();
  }

  Future<void> _permissions(Map<String, dynamic> item) async {
    final selected = (item['permissions'] as List<dynamic>? ?? []).cast<String>().toSet();
    const options = {'production': 'उत्पादन', 'sales': 'विक्री', 'worker_payment': 'कामगार पेमेंट'};
    final ok = await showDialog<bool>(context: context, builder: (dialogContext) =>
      StatefulBuilder(builder: (context, refresh) => AlertDialog(
        title: const Text('परवानग्या बदला'),
        content: Column(mainAxisSize: MainAxisSize.min, children: [
          for (final entry in options.entries)
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(entry.value),
              value: selected.contains(entry.key),
              onChanged: (value) => refresh(() { if (value == true) { selected.add(entry.key); } else { selected.remove(entry.key); } }),
            ),
        ]),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('रद्द करा')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('जतन करा')),
        ],
      )));
    if (ok == true) {
      try {
        await widget.api.updateEmployee(item['id'] as String, {'permissions': selected.toList()});
        await _load();
      } on ApiException catch (e) { if (mounted) setState(() => error = e.message); }
    }
  }
  Future<void> _active(Map<String, dynamic> item, bool value) async {
    try { await widget.api.updateEmployee(item['id'] as String, {'is_active': value}); await _load(); }
    on ApiException catch (e) { if (mounted) setState(() => error = e.message); }
  }
  Future<void> _reset(Map<String, dynamic> item) async {
    final p = TextEditingController();
    final ok = await showDialog<bool>(context: context, builder: (c) => AlertDialog(
      title: const Text('पासवर्ड रीसेट'),
      content: TextField(controller: p, obscureText: true, decoration: const InputDecoration(labelText: 'नवीन पासवर्ड (१६+ अक्षरे)')),
      actions: [TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('रद्द')), FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('रीसेट'))],
    ));
    if (ok == true) {
      try { await widget.api.resetEmployeePassword(item['id'] as String, p.text); if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('पासवर्ड रीसेट झाला.'))); }
      on ApiException catch (e) { if (mounted) setState(() => error = e.message); }
    }
    p.dispose();
  }
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('कर्मचारी')),
    floatingActionButton: FloatingActionButton.extended(onPressed: _add, icon: const Icon(Icons.person_add), label: const Text('कर्मचारी जोडा')),
    body: loading ? const Center(child: CircularProgressIndicator()) : RefreshIndicator(onRefresh: _load, child: ListView(padding: const EdgeInsets.all(16), children: [
      if (error != null) Text(error!),
      for (final value in items)
        if (value is Map<String, dynamic>)
          Card(child: Column(children: [
            ListTile(title: Text(value['display_name'] as String? ?? ''), subtitle: Text('@${value['username']}')),
            Padding(padding: const EdgeInsets.symmetric(horizontal: 16), child: Align(alignment: Alignment.centerLeft, child: Text('परवानग्या: ${(value['permissions'] as List<dynamic>? ?? []).map((v) => labels[v] ?? v).join(', ')}'))),
            SwitchListTile(title: const Text('सक्रिय खाते'), value: value['is_active'] == true, onChanged: (v) => _active(value, v)),
            Wrap(alignment: WrapAlignment.end, children: [TextButton.icon(onPressed: () => _permissions(value), icon: const Icon(Icons.tune), label: const Text('परवानग्या')), TextButton.icon(onPressed: () => _reset(value), icon: const Icon(Icons.password), label: const Text('पासवर्ड रीसेट'))]),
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
  void initState() { super.initState(); _load(); }
  Future<void> _load() async {
    try { final data = await widget.api.adminCustomers(); if (mounted) setState(() { items = data; loading = false; error = null; }); }
    on ApiException catch (e) { if (mounted) setState(() { error = e.message; loading = false; }); }
  }
  Future<void> _add() async {
    final name = TextEditingController();
    final ok = await showDialog<bool>(context: context, builder: (c) => AlertDialog(
      title: const Text('नवीन ग्राहक'), content: TextField(controller: name, decoration: const InputDecoration(labelText: 'ग्राहकाचे नाव')),
      actions: [TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('रद्द')), FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('जोडा'))],
    ));
    if (ok == true) {
      try { await widget.api.createCustomer(name.text.trim()); await _load(); }
      on ApiException catch (e) { if (mounted) setState(() => error = e.message); }
    }
    name.dispose();
  }
  Future<void> _toggle(Map<String, dynamic> item, bool value) async {
    try { await widget.api.updateCustomer(item['id'] as String, {'is_active': value}); await _load(); }
    on ApiException catch (e) { if (mounted) setState(() => error = e.message); }
  }
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('ग्राहक')),
    floatingActionButton: FloatingActionButton.extended(onPressed: _add, icon: const Icon(Icons.add), label: const Text('ग्राहक जोडा')),
    body: loading ? const Center(child: CircularProgressIndicator()) : RefreshIndicator(onRefresh: _load, child: ListView(padding: const EdgeInsets.all(16), children: [
      if (error != null) Text(error!),
      for (final value in items)
        if (value is Map<String, dynamic>) Card(child: Column(children: [
          SwitchListTile(title: Text(value['name'] as String? ?? ''), subtitle: Text(value['is_active'] == true ? 'सक्रिय' : 'निष्क्रिय'), value: value['is_active'] == true, onChanged: (v) => _toggle(value, v)),
          Align(alignment: Alignment.centerRight, child: TextButton.icon(onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => CustomerRatesScreen(api: widget.api, customer: value))), icon: const Icon(Icons.currency_rupee), label: const Text('दर व्यवस्थापन'))),
        ])),
    ])),
  );
}


class CustomerRatesScreen extends StatefulWidget {
  const CustomerRatesScreen({super.key, required this.api, required this.customer});
  final ApiClient api;
  final Map<String, dynamic> customer;
  @override
  State<CustomerRatesScreen> createState() => _CustomerRatesScreenState();
}
class _CustomerRatesScreenState extends State<CustomerRatesScreen> {
  List<dynamic> rates = [];
  bool loading = true;
  String? error;
  @override
  void initState() { super.initState(); _load(); }
  Future<void> _load() async {
    try {
      final data = await widget.api.customerRates(widget.customer['id'] as String);
      if (mounted) setState(() { rates = data; loading = false; error = null; });
    } on ApiException catch (e) { if (mounted) setState(() { error = e.message; loading = false; }); }
  }
  Future<void> _add() async {
    final amount = TextEditingController();
    var size = '4_inch';
    var date = DateTime.now();
    final ok = await showDialog<bool>(context: context, builder: (dialogContext) =>
      StatefulBuilder(builder: (context, refresh) => AlertDialog(
        title: const Text('नवीन दर नोंदवा'),
        content: Column(mainAxisSize: MainAxisSize.min, children: [
          DropdownButtonFormField<String>(
            initialValue: size,
            decoration: const InputDecoration(labelText: 'वीट आकार'),
            items: const [DropdownMenuItem(value: '4_inch', child: Text('४ इंच')), DropdownMenuItem(value: '6_inch', child: Text('६ इंच'))],
            onChanged: (value) { if (value != null) refresh(() => size = value); },
          ),
          TextField(controller: amount, keyboardType: const TextInputType.numberWithOptions(decimal: true), decoration: const InputDecoration(labelText: 'प्रति १००० विटांचा दर (₹)')),
          const SizedBox(height: 8),
          Row(children: [
            Expanded(child: Text('लागू दिनांक: ${date.day}/${date.month}/${date.year}')),
            TextButton(onPressed: () async { final picked = await showDatePicker(context: context, initialDate: date, firstDate: DateTime(2020), lastDate: DateTime(2100)); if (picked != null) refresh(() => date = picked); }, child: const Text('बदला')),
          ]),
        ]),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('रद्द करा')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('जतन करा')),
        ],
      )));
    if (ok == true) {
      final parsed = double.tryParse(amount.text.trim());
      if (parsed == null || parsed < 0) {
        if (mounted) setState(() => error = 'कृपया योग्य दर भरा.');
      } else {
        try {
          await widget.api.createCustomerRate(widget.customer['id'] as String, {
            'brick_size': size,
            'rate_per_1000': parsed.toStringAsFixed(2),
            'effective_from': '${date.year.toString().padLeft(4, '0')}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}',
          });
          await _load();
        } on ApiException catch (e) { if (mounted) setState(() => error = e.message); }
      }
    }
    amount.dispose();
  }
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text('${widget.customer['name']} — दर')),
    floatingActionButton: FloatingActionButton.extended(onPressed: _add, icon: const Icon(Icons.add), label: const Text('नवीन दर')),
    body: loading ? const Center(child: CircularProgressIndicator()) : RefreshIndicator(onRefresh: _load, child: ListView(padding: const EdgeInsets.all(16), children: [
      const Text('दर प्रति १००० विटांसाठी आहेत. नवीन दर लागू दिनांकानुसार जतन होतात; जुने दर बदलले जात नाहीत.'),
      if (error != null) Padding(padding: const EdgeInsets.symmetric(vertical: 8), child: Text(error!, style: TextStyle(color: Theme.of(context).colorScheme.error))),
      if (rates.isEmpty) const Padding(padding: EdgeInsets.only(top: 16), child: Text('दर नोंदी उपलब्ध नाहीत.')),
      for (final value in rates)
        if (value is Map<String, dynamic>)
          Card(child: ListTile(
            title: Text(value['brick_size'] == '4_inch' ? '४ इंच' : '६ इंच'),
            subtitle: Text('लागू दिनांक: ${value['effective_from']}'),
            trailing: Text('₹${value['rate_per_1000']}', style: const TextStyle(fontWeight: FontWeight.bold)),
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
  void initState() { super.initState(); _load(); }

  Future<void> _load() async {
    if (mounted) setState(() { loading = true; error = null; });
    try {
      final results = await Future.wait([
        widget.api.adminProduction(),
        widget.api.adminSales(),
        widget.api.adminWorkerPayments(),
      ]);
      if (mounted) setState(() {
        production = results[0]; sales = results[1]; payments = results[2]; loading = false;
      });
    } on ApiException catch (e) {
      if (mounted) setState(() { error = e.message; loading = false; });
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
          title: const Text('नोंदीचा फोटो'),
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
                  text: 'Red Bricks नोंदीचा फोटो',
                );
              },
              icon: const Icon(Icons.share_outlined),
              label: const Text('WhatsApp / शेअर'),
            ),
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('बंद करा'),
            ),
          ],
        ),
      );
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> _decide(String type, Map<String, dynamic> item, String status) async {
    final reason = TextEditingController();
    final accepted = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text(status == 'approved' ? 'नोंद मंजूर करा' : 'नोंद नाकारा'),
        content: TextField(
          controller: reason,
          minLines: 2,
          maxLines: 4,
          decoration: const InputDecoration(labelText: 'कारण / तपासणी नोंद (आवश्यक)'),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('रद्द करा')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('पुष्टी करा')),
        ],
      ),
    );
    if (accepted == true) {
      if (reason.text.trim().length < 3) {
        if (mounted) setState(() => error = 'कृपया किमान ३ अक्षरांचे कारण लिहा.');
      } else {
        try {
          await widget.api.decideReview(type, item['id'] as String, status, reason.text.trim());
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
          'challan_number': 'चलन क्रमांक',
          'worker_name': 'कामगाराचे नाव',
          'quantity_bricks': 'विटांचे प्रमाण',
          'cage_count': 'पिंजरे संख्या',
          'kiln_number': 'भट्टी क्रमांक',
        },
      'sales' => <String, String>{
          'challan_number': 'चलन क्रमांक',
          'vehicle_number': 'वाहन क्रमांक',
          'quantity_4_inch': '४ इंच विटांचे प्रमाण',
          'kiln_4_inch': '४ इंच भट्टी क्रमांक',
          'quantity_6_inch': '६ इंच विटांचे प्रमाण',
          'kiln_6_inch': '६ इंच भट्टी क्रमांक',
        },
      _ => <String, String>{
          'worker_name': 'कामगाराचे नाव',
          'amount': 'रक्कम',
          'payment_info': 'पेमेंट माहिती / शेरा',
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
        title: const Text('नोंद दुरुस्ती'),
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
                              ? const TextInputType.numberWithOptions(decimal: true)
                              : TextInputType.text,
                      decoration: InputDecoration(labelText: entry.value),
                    ),
                  ),
                TextField(
                  controller: reason,
                  minLines: 2,
                  maxLines: 4,
                  decoration: const InputDecoration(
                    labelText: 'दुरुस्तीचे कारण (आवश्यक)',
                  ),
                ),
              ],
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('रद्द करा'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('दुरुस्ती जतन करा'),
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
          setState(() => error = 'कृपया योग्य मूल्ये आणि किमान ३ अक्षरांचे कारण भरा.');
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
      final entries = await widget.api.reviewHistory(type, item['id'] as String);
      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('तपासणी इतिहास'),
          content: SizedBox(
            width: 420,
            child: entries.isEmpty
                ? const Text('अद्याप कोणतीही प्रशासकीय तपासणी नाही.')
                : ListView(
                    shrinkWrap: true,
                    children: entries.map((entry) => ListTile(
                      title: Text('${entry['action']}'),
                      subtitle: Text('${entry['reason']}\n${entry['created_at']}'),
                    )).toList(),
                  ),
          ),
          actions: [TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('बंद करा'))],
        ),
      );
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  String _statusLabel(dynamic status) => switch (status) {
    'approved' => 'मंजूर',
    'rejected' => 'नाकारीत',
    _ => 'प्रलंबित',
  };

  Widget _section(String type, String title, List<dynamic> values,
      String Function(Map<String, dynamic>) heading, String Function(Map<String, dynamic>) detail) =>
    Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 20),
        Text(title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        if (values.isEmpty) const Padding(padding: EdgeInsets.only(top: 8), child: Text('नोंदी उपलब्ध नाहीत.')),
        for (final value in values)
          if (value is Map<String, dynamic>)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(heading(value), style: const TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text(detail(value)),
                  const SizedBox(height: 8),
                  Row(children: [
                    Chip(label: Text('तपासणी: ${_statusLabel(value['review_status'])}')),
                    const Spacer(),
                    IconButton(
                      tooltip: 'इतिहास',
                      onPressed: () => _history(type, value),
                      icon: const Icon(Icons.history),
                    ),
                  ]),
                  if ((value['review_note'] as String?)?.isNotEmpty == true)
                    Text('शेरा: ${value['review_note']}'),
                  Wrap(spacing: 8, children: [
                    if (value['photo_id'] is String)
                      OutlinedButton.icon(
                        onPressed: () => _showPhoto(value['photo_id'] as String),
                        icon: const Icon(Icons.photo_outlined),
                        label: const Text('फोटो / शेअर'),
                      ),
                    OutlinedButton.icon(
                      onPressed: () => _correct(type, value),
                      icon: const Icon(Icons.edit_outlined),
                      label: const Text('दुरुस्ती'),
                    ),
                    OutlinedButton.icon(
                      onPressed: () => _decide(type, value, 'approved'),
                      icon: const Icon(Icons.check),
                      label: const Text('मंजूर'),
                    ),
                    OutlinedButton.icon(
                      onPressed: () => _decide(type, value, 'rejected'),
                      icon: const Icon(Icons.close),
                      label: const Text('नाकारा'),
                    ),
                  ]),
                ]),
              ),
            ),
      ],
    );

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('नोंद पुनरावलोकन')),
    body: loading
      ? const Center(child: CircularProgressIndicator())
      : RefreshIndicator(
          onRefresh: _load,
          child: ListView(padding: const EdgeInsets.all(16), children: [
            const Text('प्रत्येक मंजुरी, नकार आणि दुरुस्ती कारणासह नोंदवली जाते. दुरुस्तीपूर्वीची व नंतरची माहिती ऑडिट इतिहासात जतन होते; दुरुस्तीनंतर मंजुरी पुन्हा प्रलंबित होते.'),
            if (error != null) Padding(
              padding: const EdgeInsets.symmetric(vertical: 12),
              child: Text(error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
            ),
            _section('production', 'उत्पादन नोंदी', production, (v) =>
              'चलन: ${v['challan_number']} • ${v['production_date']}',
              (v) => '${v['worker_name']} • ${v['brick_size']} • ${v['quantity_bricks']} विटा • पिंजरे: ${v['cage_count']} • भट्टी: ${v['kiln_number']}'),
            _section('sales', 'विक्री नोंदी', sales, (v) =>
              'चलन: ${v['challan_number']} • ${v['sale_date']}',
              (v) => 'वाहन: ${v['vehicle_number']} • ४ इंच: ${v['quantity_4_inch']} • ६ इंच: ${v['quantity_6_inch']}'),
            _section('worker_payment', 'कामगार पेमेंट नोंदी', payments, (v) =>
              '${v['worker_name']} • ${v['payment_date']}',
              (v) => '${v['payment_type']} • ₹${v['amount']} • ${v['payment_info'] ?? ''}'),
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
  void initState() { super.initState(); _load(); }

  Future<void> _load() async {
    try {
      final data = await widget.api.syncJobs();
      if (mounted) setState(() { items = data; loading = false; error = null; });
    } on ApiException catch (e) {
      if (mounted) setState(() { error = e.message; loading = false; });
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
          title: const Text('सिंक तपासणी निकाली काढा'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                DropdownButtonFormField<String>(
                  initialValue: action,
                  decoration: const InputDecoration(labelText: 'निकाल'),
                  items: const [
                    DropdownMenuItem(
                      value: 'mark_synced',
                      child: Text('शीटमध्ये नोंद आढळली'),
                    ),
                    DropdownMenuItem(
                      value: 'retry',
                      child: Text('शीटमध्ये नोंद नाही — पुन्हा पाठवा'),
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
                      labelText: 'स्प्रेडशीट रेंज (उदा. A12:K12)',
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
                      'मी शीट तपासली आहे; ही नोंद अस्तित्वात नाही.',
                    ),
                  ),
                const SizedBox(height: 12),
                TextField(
                  controller: reason,
                  minLines: 2,
                  maxLines: 4,
                  decoration: const InputDecoration(
                    labelText: 'तपासणीचे कारण (आवश्यक)',
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('रद्द करा'),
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
              child: const Text('निकाल जतन करा'),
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
    'pending' => 'प्रलंबित',
    'processing' => 'प्रक्रियेत',
    'synced' => 'सिंक पूर्ण',
    'failed' => 'अयशस्वी',
    'manual_review' => 'मॅन्युअल तपासणी आवश्यक',
    _ => '$status',
  };

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('स्प्रेडशीट सिंक')),
    body: loading
      ? const Center(child: CircularProgressIndicator())
      : RefreshIndicator(
          onRefresh: _load,
          child: ListView(padding: const EdgeInsets.all(16), children: [
            const Text('कॉन्फिगर केलेला worker दर ५ मिनिटांनी एक प्रलंबित नोंद पाठवतो. सिंक पूर्ण होईपर्यंत नोंद प्रलंबित राहते.'),
            const SizedBox(height: 8),
            const Text('मॅन्युअल तपासणी आवश्यक म्हणजे Google Sheets मधील परिणाम अनिश्चित आहे किंवा दुरुस्तीची पद्धत मंजूर झालेली नाही. अशा नोंदी पुन्हा पाठवू नका; आधी शीट तपासा.'),
            if (error != null)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Text(error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
              ),
            if (items.isEmpty) const Padding(
              padding: EdgeInsets.only(top: 20),
              child: Text('सिंक नोंदी उपलब्ध नाहीत.'),
            ),
            for (final value in items)
              if (value is Map<String, dynamic>)
                Card(
                  child: ListTile(
                    title: Text('${value['submission_type']} • ${_statusLabel(value['status'])}'),
                    subtitle: Text(
                      'प्रयत्न: ${value['attempt_count']}'
                      '${value['spreadsheet_row'] == null ? '' : '\nशीट रेंज: ${value['spreadsheet_row']}'}'
                      '${value['last_error'] == null ? '' : '\n${value['last_error']}'}',
                    ),
                    trailing: value['status'] == 'failed'
                        ? IconButton(
                            tooltip: 'पुन्हा प्रयत्न करा',
                            onPressed: () => _retry(value['id'] as String),
                            icon: const Icon(Icons.refresh),
                          )
                        : value['status'] == 'manual_review'
                            ? IconButton(
                                tooltip: 'तपासणी निकाली काढा',
                                onPressed: () => _resolve(value['id'] as String),
                                icon: const Icon(Icons.fact_check_outlined),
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
    setState(() { busy = true; error = null; });
    try {
      final picked = await ImagePicker().pickImage(source: source);
      if (picked == null) return;
      final original = await picked.readAsBytes();
      final decoded = img.decodeImage(original);
      if (decoded == null) {
        setState(() => error = 'फोटो वाचता आला नाही. दुसरा फोटो निवडा.');
        return;
      }
      final longestSide = decoded.width > decoded.height ? decoded.width : decoded.height;
      final resized = longestSide > 1600
          ? img.copyResize(
              decoded,
              width: (decoded.width * 1600 / longestSide).round(),
              height: (decoded.height * 1600 / longestSide).round(),
            )
          : decoded;
      final compressed = Uint8List.fromList(img.encodeJpg(resized, quality: 82));
      if (compressed.length > 3000000) {
        setState(() => error = 'फोटो ३ MB पेक्षा मोठा आहे. कमी आकाराचा फोटो निवडा.');
        return;
      }
      widget.onChanged(compressed);
    } catch (_) {
      if (mounted) setState(() => error = 'फोटो निवडता आला नाही. पुन्हा प्रयत्न करा.');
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
            const Text('फोटो (आवश्यक)', style: TextStyle(fontWeight: FontWeight.w600)),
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
                  Expanded(child: Text('फोटो तयार आहे • ${(widget.value!.length / 1024).toStringAsFixed(0)} KB')),
                  IconButton(
                    tooltip: 'फोटो काढा',
                    onPressed: busy ? null : () => widget.onChanged(null),
                    icon: const Icon(Icons.delete_outline),
                  ),
                ],
              )
            else
              const Text('नोंद पाठवण्यापूर्वी फोटो जोडा.'),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              children: [
                OutlinedButton.icon(
                  onPressed: busy ? null : () => _pick(ImageSource.camera),
                  icon: const Icon(Icons.photo_camera_outlined),
                  label: const Text('कॅमेरा'),
                ),
                OutlinedButton.icon(
                  onPressed: busy ? null : () => _pick(ImageSource.gallery),
                  icon: const Icon(Icons.photo_library_outlined),
                  label: const Text('गॅलरी'),
                ),
              ],
            ),
            if (busy) const LinearProgressIndicator(),
            if (error != null)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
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
    setState(() { busy = true; message = null; success = false; queuedOffline = false; });
    try {
      final result = await action();
      setState(() {
        success = true;
        queuedOffline = result['queued_offline'] == true;
        message = queuedOffline
            ? 'इंटरनेट उपलब्ध नाही. नोंद सुरक्षितपणे जतन केली आहे; पुढील लॉगिनवेळी इंटरनेट उपलब्ध असल्यास पाठवली जाईल.'
            : 'नोंद यशस्वीरीत्या जतन झाली.';
        submissionKey = const Uuid().v4();
      });
    } on ApiException catch (e) {
      setState(() { message = e.message; success = false; queuedOffline = false; });
    } catch (_) {
      setState(() { message = 'नोंद जतन करता आली नाही. पुन्हा प्रयत्न करा.'; });
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Widget statusMessage() => message == null
      ? const SizedBox.shrink()
      : Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Text(message!, style: TextStyle(color: queuedOffline ? Colors.orange.shade800 : success ? Colors.green.shade700 : Colors.red.shade700)),
        );

  Widget field(TextEditingController controller, String label, {TextInputType keyboard = TextInputType.text, bool required = true}) =>
      Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: TextField(
          controller: controller,
          keyboardType: keyboard,
          decoration: InputDecoration(labelText: label, suffixText: required ? '*' : null),
        ),
      );

  Widget dateField(DateTime value, ValueChanged<DateTime> onChanged) =>
      Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: OutlinedButton.icon(
          onPressed: busy ? null : () async {
            final picked = await showDatePicker(
              context: context,
              initialDate: value,
              firstDate: DateTime(2020),
              lastDate: DateTime(2100),
              helpText: 'तारीख निवडा',
            );
            if (picked != null) onChanged(picked);
          },
          icon: const Icon(Icons.calendar_today_outlined),
          label: Text('तारीख: ${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}'),
        ),
      );

  String dateValue(DateTime value) =>
      '${value.year.toString().padLeft(4, '0')}-${value.month.toString().padLeft(2, '0')}-${value.day.toString().padLeft(2, '0')}';

  Widget submitButton() => SizedBox(
        width: double.infinity,
        child: FilledButton.icon(
          onPressed: busy ? null : submit,
          icon: busy ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.save_outlined),
          label: Text(busy ? 'जतन होत आहे...' : 'नोंद जतन करा'),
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
  void dispose() { challan.dispose(); worker.dispose(); quantity.dispose(); cages.dispose(); kiln.dispose(); super.dispose(); }

  @override
  Future<void> submit() async {
    if ([challan, worker, quantity, cages, kiln].any((c) => c.text.trim().isEmpty)) {
      setState(() => message = 'सर्व आवश्यक माहिती भरा.');
      return;
    }
    final q = int.tryParse(quantity.text), cageCount = int.tryParse(cages.text);
    if (q == null || q < 0 || cageCount == null || cageCount < 0) {
      setState(() => message = 'प्रमाण आणि पिंजरे संख्या योग्य भरा.');
      return;
    }
    if (photoBytes == null) {
      setState(() => message = 'कृपया उत्पादनाचा फोटो जोडा.');
      return;
    }
    await send(() async {
      final photo = await widget.api.uploadPhoto('production', submissionKey, photoBytes!);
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
    appBar: AppBar(title: const Text('तयार मालाचे उत्पादन')),
    body: ListView(padding: const EdgeInsets.all(20), children: [
      statusMessage(),
      field(challan, 'चलन क्रमांक'),
      dateField(productionDate, (v) => setState(() => productionDate = v)),
      field(worker, 'आळेवाले / कामगाराचे नाव'),
      DropdownButtonFormField<String>(
        initialValue: size,
        decoration: const InputDecoration(labelText: 'वीट आकार'),
        items: const [DropdownMenuItem(value: '4_inch', child: Text('४ इंच')), DropdownMenuItem(value: '6_inch', child: Text('६ इंच'))],
        onChanged: (v) => setState(() => size = v ?? size),
      ),
      const SizedBox(height: 14),
      field(quantity, 'विटांचे प्रमाण', keyboard: TextInputType.number),
      field(cages, 'पिंजरे संख्या', keyboard: TextInputType.number),
      field(kiln, 'भट्टी क्रमांक'),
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
  void dispose() { worker.dispose(); amount.dispose(); info.dispose(); super.dispose(); }

  @override
  Future<void> submit() async {
    final value = num.tryParse(amount.text.trim());
    if (worker.text.trim().isEmpty || value == null || value <= 0) {
      setState(() => message = 'कामगाराचे नाव आणि योग्य रक्कम भरा.');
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
    appBar: AppBar(title: const Text('आळेवाले पेमेंट')),
    body: ListView(padding: const EdgeInsets.all(20), children: [
      statusMessage(),
      dateField(paymentDate, (v) => setState(() => paymentDate = v)),
      field(worker, 'आळेवाले / कामगाराचे नाव'),
      DropdownButtonFormField<String>(
        initialValue: type,
        decoration: const InputDecoration(labelText: 'पेमेंट प्रकार'),
        items: const [DropdownMenuItem(value: 'advance', child: Text('अॅडव्हान्स')), DropdownMenuItem(value: 'weekly_salary', child: Text('आठवड्याचा पगार'))],
        onChanged: (v) => setState(() => type = v ?? type),
      ),
      const SizedBox(height: 14),
      field(amount, 'रक्कम (₹)', keyboard: const TextInputType.numberWithOptions(decimal: true)),
      field(info, 'पेमेंट माहिती / शेरा', required: false),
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
  String size = '4_inch';
  bool additional4 = false;
  bool loadingCustomers = true;
  DateTime saleDate = DateTime.now();
  Uint8List? photoBytes;

  @override
  void initState() { super.initState(); _loadCustomers(); }

  Future<void> _loadCustomers() async {
    try {
      customers = await widget.api.activeCustomers();
      if (customers.isNotEmpty) customerId = customers.first['id'] as String;
    } on ApiException catch (e) {
      message = e.message;
    } finally {
      if (mounted) setState(() => loadingCustomers = false);
    }
  }

  @override
  void dispose() {
    challan.dispose(); vehicle.dispose(); qty4.dispose(); kiln4.dispose(); qty6.dispose(); kiln6.dispose(); super.dispose();
  }

  @override
  Future<void> submit() async {
    if (challan.text.trim().isEmpty || vehicle.text.trim().isEmpty || customerId == null) {
      setState(() => message = 'चलन, वाहन आणि ग्राहक निवडा.');
      return;
    }
    final q4 = size == '4_inch' || additional4 ? int.tryParse(qty4.text) : 0;
    final q6 = size == '6_inch' ? int.tryParse(qty6.text) : 0;
    if ((q4 == null || q4 < 0) || (q6 == null || q6 <= 0 && size == '6_inch')) {
      setState(() => message = 'विटांचे प्रमाण योग्य भरा.');
      return;
    }
    if (size == '4_inch' && (q4 <= 0 || kiln4.text.trim().isEmpty)) {
      setState(() => message = '४ इंच प्रमाण आणि भट्टी क्रमांक भरा.');
      return;
    }
    if (size == '6_inch' && kiln6.text.trim().isEmpty) {
      setState(() => message = '६ इंच भट्टी क्रमांक भरा.');
      return;
    }
    if (additional4 && (q4 <= 0 || kiln4.text.trim().isEmpty)) {
      setState(() => message = 'अतिरिक्त ४ इंच विटांचे प्रमाण आणि भट्टी क्रमांक भरा.');
      return;
    }
    if (photoBytes == null) {
      setState(() => message = 'कृपया विक्रीचा फोटो जोडा.');
      return;
    }
    await send(() async {
      final photo = await widget.api.uploadPhoto('sales', submissionKey, photoBytes!);
      return widget.api.submit('/api/v1/sales', {
        'idempotency_key': submissionKey,
        'challan_number': challan.text.trim(),
        'sale_date': dateValue(saleDate),
        'vehicle_number': vehicle.text.trim(),
        'customer_id': customerId,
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
    appBar: AppBar(title: const Text('विक्री')),
    body: loadingCustomers
        ? const Center(child: CircularProgressIndicator())
        : ListView(padding: const EdgeInsets.all(20), children: [
            statusMessage(),
            if (customers.isEmpty)
              const Text('सक्रिय ग्राहक उपलब्ध नाहीत. प्रशासकाशी संपर्क साधा.')
            else ...[
              field(challan, 'चलन क्रमांक'),
              dateField(saleDate, (v) => setState(() => saleDate = v)),
              field(vehicle, 'वाहन क्रमांक'),
              DropdownButtonFormField<String>(
                initialValue: customerId,
                decoration: const InputDecoration(labelText: 'ग्राहक'),
                items: customers.map((c) => DropdownMenuItem<String>(value: c['id'] as String, child: Text(c['name'] as String))).toList(),
                onChanged: (v) => setState(() => customerId = v),
              ),
              const SizedBox(height: 14),
              DropdownButtonFormField<String>(
                initialValue: size,
                decoration: const InputDecoration(labelText: 'मुख्य वीट आकार'),
                items: const [DropdownMenuItem(value: '4_inch', child: Text('४ इंच')), DropdownMenuItem(value: '6_inch', child: Text('६ इंच'))],
                onChanged: (v) => setState(() { size = v ?? size; additional4 = false; }),
              ),
              const SizedBox(height: 14),
              if (size == '4_inch') ...[
                field(qty4, '४ इंच विटांचे प्रमाण', keyboard: TextInputType.number),
                field(kiln4, '४ इंच भट्टी क्रमांक'),
              ] else ...[
                field(qty6, '६ इंच विटांचे प्रमाण', keyboard: TextInputType.number),
                field(kiln6, '६ इंच भट्टी क्रमांक'),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('अतिरिक्त ४ इंच विटा आहेत का?'),
                  value: additional4,
                  onChanged: (v) => setState(() => additional4 = v),
                ),
                if (additional4) ...[
                  field(qty4, '४ इंच विटांचे प्रमाण', keyboard: TextInputType.number),
                  field(kiln4, '४ इंच भट्टी क्रमांक'),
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
