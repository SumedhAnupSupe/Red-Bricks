import 'package:flutter/material.dart';

void main() {
  runApp(const RedBricksApp());
}

class RedBricksApp extends StatelessWidget {
  const RedBricksApp({super.key});

  @override
  Widget build(BuildContext context) {
    const brickRed = Color(0xFF9B3528);
    return MaterialApp(
      title: 'Red Bricks',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: brickRed),
        useMaterial3: true,
        fontFamily: 'NotoSansDevanagari',
      ),
      home: const Scaffold(
        body: SafeArea(
          child: Center(
            child: Text(
              'रेड ब्रिक्स',
              style: TextStyle(fontSize: 28, fontWeight: FontWeight.w700),
            ),
          ),
        ),
      ),
    );
  }
}
