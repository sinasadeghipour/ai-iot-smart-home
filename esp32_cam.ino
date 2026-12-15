#include "esp_camera.h"
#include <WiFi.h>
#include "esp_http_server.h"

// ---------- Wi-Fi Configuration ----------
const char* ssid = "YOUR_WIFI_SSID";          // Replace with your Wi-Fi SSID
const char* password = "YOUR_WIFI_PASSWORD";  // Replace with your Wi-Fi password

// ---------- ESP32-CAM Pin Definitions ----------
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22
#define LED_GPIO_NUM       4 // High-power onboard flash LED pin

void setupCamera() {
    camera_config_t config;
    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer = LEDC_TIMER_0;
    config.pin_d0 = Y2_GPIO_NUM;
    config.pin_d1 = Y3_GPIO_NUM;
    config.pin_d2 = Y4_GPIO_NUM;
    config.pin_d3 = Y5_GPIO_NUM;
    config.pin_d4 = Y6_GPIO_NUM;
    config.pin_d5 = Y7_GPIO_NUM;
    config.pin_d6 = Y8_GPIO_NUM;
    config.pin_d7 = Y9_GPIO_NUM;
    config.pin_xclk = XCLK_GPIO_NUM;
    config.pin_pclk = PCLK_GPIO_NUM;
    config.pin_vsync = VSYNC_GPIO_NUM;
    config.pin_href = HREF_GPIO_NUM;
    config.pin_sscb_sda = SIOD_GPIO_NUM;
    config.pin_sscb_scl = SIOC_GPIO_NUM;
    config.pin_pwdn = PWDN_GPIO_NUM;
    config.pin_reset = RESET_GPIO_NUM;
    config.xclk_freq_hz = 20000000;
    config.pixel_format = PIXFORMAT_JPEG;
    config.fb_count = 1;
    config.jpeg_quality = 10;
    config.frame_size = FRAMESIZE_UXGA;

    if(esp_camera_init(&config) != ESP_OK) {
        Serial.println("Camera init failed!");
        while(1);
    }
}

// --- Handler: Flash LED Control ---
esp_err_t flash_handler(httpd_req_t *req) {
    char query[100];
    char param[10];
    
    if(httpd_req_get_url_query_str(req, query, sizeof(query)) == ESP_OK) {
        if(httpd_query_key_value(query, "state", param, sizeof(param)) == ESP_OK) {
            int state = atoi(param);
            digitalWrite(LED_GPIO_NUM, state ? HIGH : LOW); // 1=On, 0=Off
            httpd_resp_send(req, "OK", HTTPD_RESP_USE_STRLEN);
            return ESP_OK;
        }
    }
    httpd_resp_send_500(req);
    return ESP_FAIL;
}

// --- Handler: Image Capture ---
esp_err_t get_handler(httpd_req_t *req) {
    int quality = 10;
    bool flash = false;
    int brightness = 0;
    int contrast = 0;

    char query[150];
    if(httpd_req_get_url_query_str(req, query, sizeof(query)) == ESP_OK) {
        char param[16];
        if(httpd_query_key_value(query, "quality", param, sizeof(param)) == ESP_OK) quality = atoi(param);
        if(httpd_query_key_value(query, "flash", param, sizeof(param)) == ESP_OK) flash = (String(param) == "on");
        if(httpd_query_key_value(query, "brightness", param, sizeof(param)) == ESP_OK) brightness = atoi(param);
        if(httpd_query_key_value(query, "contrast", param, sizeof(param)) == ESP_OK) contrast = atoi(param);
    }

    sensor_t * s = esp_camera_sensor_get();
    s->set_quality(s, quality);
    s->set_brightness(s, brightness);
    s->set_contrast(s, contrast);

    // Turn on flash if requested
    if(flash) digitalWrite(LED_GPIO_NUM, HIGH);

    // Flush stale frame buffer
    camera_fb_t * fb = esp_camera_fb_get();
    esp_camera_fb_return(fb); 
    
    // Capture fresh frame
    fb = esp_camera_fb_get();
    if(!fb) {
        digitalWrite(LED_GPIO_NUM, LOW);
        httpd_resp_send_500(req);
        return ESP_FAIL;
    }

    httpd_resp_set_type(req, "image/jpeg");
    httpd_resp_set_hdr(req, "Content-Disposition", "inline; filename=capture.jpg");
    esp_err_t res = httpd_resp_send(req, (const char *)fb->buf, fb->len);

    esp_camera_fb_return(fb);
    
    // Turn off flash after capture to save power
    if(flash) digitalWrite(LED_GPIO_NUM, LOW);

    return res;
}

void setup() {
    Serial.begin(115200);
    pinMode(LED_GPIO_NUM, OUTPUT);
    digitalWrite(LED_GPIO_NUM, LOW); // Default OFF

    setupCamera();

    WiFi.begin(ssid, password);
    while(WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }
    Serial.println("\nWiFi Connected!");
    Serial.println(WiFi.localIP());

    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    httpd_handle_t server = NULL;
    if(httpd_start(&server, &config) == ESP_OK) {
        // Image capture endpoint
        httpd_uri_t get_uri = { .uri = "/get_picture", .method = HTTP_GET, .handler = get_handler, .user_ctx = NULL };
        httpd_register_uri_handler(server, &get_uri);
        
        // Flash control endpoint
        httpd_uri_t flash_uri = { .uri = "/flash", .method = HTTP_GET, .handler = flash_handler, .user_ctx = NULL };
        httpd_register_uri_handler(server, &flash_uri);
    }
}

void loop() { delay(1000); }