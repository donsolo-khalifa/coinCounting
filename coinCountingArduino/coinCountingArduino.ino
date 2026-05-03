#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <cvzone.h>

LiquidCrystal_I2C lcd(0x27, 16, 2);

// Receive 2 values (CFA, SAR)
SerialData serialData(2, 5);

int valsRec[2];

void setup() {
  Serial.begin(9600);
  serialData.begin(9600);

  lcd.init();
  lcd.backlight();

  lcd.setCursor(0, 0);
  lcd.print("Coin Counter");
  delay(2000);
  lcd.clear();
}

void loop() {

  serialData.Get(valsRec);

  int cfa = valsRec[0];
  int sar = valsRec[1];

  // Display (16x2 LCD constraint)
  lcd.setCursor(0, 0);
  lcd.print("CFA: ");
  lcd.print(cfa);
  lcd.print("     "); // clear leftovers

  lcd.setCursor(0, 1);
  lcd.print("SAR: ");
  lcd.print(sar);
  lcd.print("     ");

  delay(200);
}