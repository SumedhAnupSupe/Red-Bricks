// Choices verified against the supplied Google Forms exports.
// Keep original values for spreadsheet compatibility; show English first.
const productionWorkers = <String, String>{
  'छगन': 'Chhagan',
  'देवीदास': 'Devidas',
  'भाऊराव': 'Bhaurao',
  'भास्कर': 'Bhaskar',
  'विष्णू': 'Vishnu',
  'शिवराम': 'Shivram',
  'रमाकांत': 'Ramakant',
  'छत्रपाल': 'Chhatrapal',
  'वसंत': 'Vasant',
};
const paymentWorkers = <String, String>{
  'छगन': 'Chhagan',
  'देवीदास': 'Devidas',
  'भाऊराव': 'Bhaurao',
  'भास्कर': 'Bhaskar',
  'विष्णू': 'Vishnu',
  'शिवराम': 'Shivram',
  'रमाकांत': 'Ramakant',
  'छत्रपाल': 'Chhatrapal',
  'भटकर वसंत': 'Bhatkar Vasant',
  'अनुप सुपे डिपार्टमेंट': 'Anup Supe Department',
};
const productionKilns = <String, String>{
  'करणी': 'Karni',
  'भिजलेला माल': 'Wet stock',
  'माचन': 'Machan',
  '6"-1': '6"-1',
  '6"-2': '6"-2',
  '4"-3': '4"-3',
  '4"-4': '4"-4',
  '6"-5': '6"-5',
  '6"-6': '6"-6',
  '4"-7': '4"-7',
  '4"-8': '4"-8',
  '4"-9': '4"-9',
  '6"-10': '6"-10',
  '6"-11': '6"-11',
};
const salesKilns4 = <String, String>{
  'भोर': 'Bhor',
  'विजय कं काळ': 'Vijay Kankal',
  'बाहेरची वीट': 'External bricks',
  '4"-3': '4"-3',
  '4"-4': '4"-4',
  '4"-7': '4"-7',
  '4"-8': '4"-8',
  '4"-9': '4"-9',
};
const salesKilns6 = <String, String>{
  'भोर': 'Bhor',
  'वीजय कं काळ ची वीट': 'Vijay Kankal bricks',
  'बाहेरची वीट': 'External bricks',
  '6"-1': '6"-1',
  '6"-2': '6"-2',
  '6"-5': '6"-5',
  '6"-6': '6"-6',
  '6"-10': '6"-10',
};
const salesVehicles = <String, String>{
  'MH - 04 - CP - 8938': 'MH - 04 - CP - 8938',
  'MH - 15 - DK - 4361': 'MH - 15 - DK - 4361',
};

String normalizedNumber(String value) =>
    String.fromCharCodes(value.trim().runes.map((rune) =>
        rune >= 0x0966 && rune <= 0x096f ? rune - 0x0966 + 0x30 : rune));
