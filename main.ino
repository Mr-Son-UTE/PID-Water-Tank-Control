const int trig = 8;
const int echo = 9;
const int bomPin = 10;
const int xaPin = 5;

unsigned long thoigian;
int khoangcach;
int bom;
int bomState = 0;
int status = 0;
int hd;
int t = 0;
int xa;
int xaState = 0;
float time = 10;
// Bộ lọc
const int filterSize = 3;
int distanceBuffer[filterSize];
int bufferIndex = 0;

void setup() {
  Serial.begin(115200);
  while (!Serial);
  pinMode(trig, OUTPUT);
  pinMode(echo, INPUT);
  pinMode(bomPin, OUTPUT);
  pinMode(xaPin, OUTPUT);
  digitalWrite(bomPin, LOW);
  pinMode(xaPin, LOW);
  // Khởi tạo mảng lọc
  for (int i = 0; i < filterSize; i++) {
    distanceBuffer[i] = 0;
  }
}

int getFilteredDistance() {
  long sum = 0;
  for (int i = 0; i < filterSize; i++) {
    sum += distanceBuffer[i];
  }
  return sum / filterSize;
}
void loop() {
  if (Serial.available() > 0) {
    hd = Serial.read();
  }
  while ( hd == 1)
  {
    digitalWrite(trig, HIGH);    
    delayMicroseconds(time);       
    digitalWrite(trig, LOW);     
    delayMicroseconds(time);       

  // Đo thời gian phản xạ từ chân echo
  thoigian = pulseIn(echo, HIGH);
  khoangcach = int(thoigian / 2 / 29.412);

  // Loại bỏ giá trị bất thường
  if (khoangcach > 200 || khoangcach < 0) {
    return;
  }

  // Thêm giá trị đo vào bộ lọc
  distanceBuffer[bufferIndex] = khoangcach;
  bufferIndex = (bufferIndex + 1) % filterSize;

  // Lấy khoảng cách đã lọc
  int filteredDistance = getFilteredDistance();

  // Gửi dữ liệu trước và sau khi lọc
  delay(200);
  Serial.println(filteredDistance);

  // Kiểm tra dữ liệu từ Serial
  if (Serial.available() > 0) {
    bom = Serial.read();
    status = 1;
  }

  if (status == 1 ) {
    if (bom == 1) {
      bomState = 1; // Kích hoạt trạng thái bơm
    }
    if (bom == 0) {
      bomState = 0;
    }  
  }
  if ( status == 1 && bom == 0)
  {
    status = 0;
  }
  if (status == 0) {
    if (filteredDistance > 25) {
      bomState = 1; // Kích hoạt trạng thái bơm
    }
    if (filteredDistance < 10) {
      bomState = 0;
    }
  
  }
  // Cập nhật trạng thái bơm
  digitalWrite(bomPin, bomState == 1 ? HIGH : LOW);
  time = filteredDistance * 10;
  delay(300); // Chờ trước khi thực hiện lần tiếp theo
  }

}
