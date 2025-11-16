import pygame
import cv2
import numpy as np
from ultralytics import YOLO
import sys
import pyWord
import os
from datetime import datetime, timedelta, timezone

# UI Colors, BG color set to #9DDDB (RGB 157,221,219)
BG_COLOR = (157, 221, 219)
GREEN = (0, 150, 70)
LIGHT_GREEN = (144, 238, 144)
BLACK = (0, 0, 0)
GRAY = (130, 130, 130)
ERROR_RED = (200, 0, 0)
WHITE = (255, 255, 255)

class SizeCalculator:
    def __init__(self, focal_length=666):
        self.focal_length = focal_length

    def calculate_actual_size(self, pixel_width, pixel_height, distance_estimate=1.0):
        actual_width = (pixel_width * distance_estimate) / self.focal_length
        actual_height = (pixel_height * distance_estimate) / self.focal_length
        return actual_width, actual_height

    def draw_xy_scales(self, image, x1, y1, x2, y2, actual_width, actual_height):
        scale_color = (0, 255, 255)  # Yellow
        text_color = (255, 255, 255)  # White
        offset = 15

        x_scale_y = y2 + offset
        cv2.line(image, (x1, x_scale_y), (x2, x_scale_y), scale_color, 2)
        x_center = (x1 + x2) // 2
        cv2.line(image, (x1, x_scale_y - 5), (x1, x_scale_y + 5), scale_color, 2)
        cv2.line(image, (x_center, x_scale_y - 5), (x_center, x_scale_y + 5), scale_color, 2)
        cv2.line(image, (x2, x_scale_y - 5), (x2, x_scale_y + 5), scale_color, 2)
        cv2.putText(image, "0", (x1 - 5, x_scale_y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)
        cv2.putText(image, f"{(actual_width / 2) * 1000:.1f}mm", (x_center - 15, x_scale_y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)
        cv2.putText(image, f"{actual_width * 1000:.1f}mm", (x2 - 15, x_scale_y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)

        y_scale_x = x1 - offset
        cv2.line(image, (y_scale_x, y1), (y_scale_x, y2), scale_color, 2)
        y_center = (y1 + y2) // 2
        cv2.line(image, (y_scale_x - 5, y2), (y_scale_x + 5, y2), scale_color, 2)
        cv2.line(image, (y_scale_x - 5, y_center), (y_scale_x + 5, y_center), scale_color, 2)
        cv2.line(image, (y_scale_x - 5, y1), (y_scale_x + 5, y1), scale_color, 2)
        cv2.putText(image, "0", (y_scale_x - 20, y2 + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)
        cv2.putText(image, f"{(actual_height / 2) * 1000:.1f}mm", (y_scale_x - 45, y_center + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)
        cv2.putText(image, f"{actual_height * 1000:.1f}mm", (y_scale_x - 45, y1 + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)

class Button:
    def __init__(self, x, y, width, height, text, color=GREEN, hover_color=LIGHT_GREEN, text_color=WHITE):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.current_color = color
        self.text_color = text_color
        self.font = pygame.font.SysFont('Arial', 28, bold=True)

    def draw(self, screen):
        pygame.draw.rect(screen, self.current_color, self.rect, border_radius=10)
        pygame.draw.rect(screen, BLACK, self.rect, 2, border_radius=10)

        # Support multiline text with \n
        lines = self.text.split('\n')
        total_height = 0
        text_surfaces = []
        for line in lines:
            surf = self.font.render(line, True, self.text_color)
            text_surfaces.append(surf)
            total_height += surf.get_height()

        y_offset = self.rect.y + (self.rect.height - total_height) // 2
        for surf in text_surfaces:
            text_rect = surf.get_rect(centerx=self.rect.centerx, y=y_offset)
            screen.blit(surf, text_rect)
            y_offset += surf.get_height()

    def is_hovered(self, pos):
        if self.rect.collidepoint(pos):
            self.current_color = self.hover_color
            return True
        self.current_color = self.color
        return False

def cv2_to_pygame(image):
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    return pygame.image.frombuffer(image.tobytes(), image.shape[1::-1], "RGB")

def capture_camera_frame(name,display_frame, width, height, save_folder="output/image"):
    if not os.path.exists(save_folder):
        os.makedirs(save_folder)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"{name}_{width * 1000:.1f}x{height * 1000:.1f}_{timestamp}.jpg"
    filepath = os.path.join(save_folder, filename)
    cv2.imwrite(filepath, display_frame)
    return filepath

aircraft_data = {}

def location_input_screen(pre_save_data, return_func):
    pygame.init()
    screen_width = 1280
    screen_height = 720
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Enter Location")

    font_title = pygame.font.SysFont('Arial', 44, bold=True)
    font_label = pygame.font.SysFont('Arial', 30)
    font_input = pygame.font.SysFont('Arial', 34)
    font_button = pygame.font.SysFont('Arial', 36, bold=True)

    input_rect = pygame.Rect(440, 300, 400, 60)
    input_color_active = GREEN
    input_color_inactive = (150, 255, 200)
    input_color = input_color_inactive
    active = False
    user_text = ""

    submit_button = Button(540, 420, 200, 65, "Submit")

    clock = pygame.time.Clock()
    running = True
    while running:
        mouse_pos = pygame.mouse.get_pos()
        submit_button.is_hovered(mouse_pos)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN:
                if input_rect.collidepoint(event.pos):
                    active = True
                else:
                    active = False
                input_color = input_color_active if active else input_color_inactive
                if submit_button.is_hovered(event.pos):
                    aircraft_data["location"] = user_text.strip()
                    aircraft_data.update(pre_save_data)
                    running = False
                    return_func()
                    return

            if event.type == pygame.KEYDOWN and active:
                if event.key == pygame.K_BACKSPACE:
                    user_text = user_text[:-1]
                elif event.key == pygame.K_RETURN:
                    aircraft_data["location"] = user_text.strip()
                    aircraft_data.update(pre_save_data)
                    running = False
                    return_func()
                    return
                else:
                    user_text += event.unicode

        screen.fill(BG_COLOR)
        title_surf = font_title.render("Enter Damage Location", True, GREEN)
        screen.blit(title_surf, ((screen_width - title_surf.get_width()) // 2, 180))
        label_surf = font_label.render("Location:", True, GREEN)
        screen.blit(label_surf, (input_rect.x, input_rect.y - 40))

        pygame.draw.rect(screen, input_color, input_rect, 2, border_radius=8)
        text_surf = font_input.render(user_text, True, BLACK)
        screen.blit(text_surf, (input_rect.x + 8, input_rect.y + 12))

        submit_button.draw(screen)

        pygame.display.flip()
        clock.tick(60)

def yolo():
    detected_class_name = ""
    pygame.init()

    screen_width = 1280
    screen_height = 720
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Defect Detection with Size Measurement")

    pygame.mixer.init()

    try:
        warning_sound = pygame.mixer.Sound('model/warning.wav')
        sound_loaded = True
    except:
        print("Warning: Could not load warning.wav sound file")
        sound_loaded = False

    cam_width = 640
    cam_height = 640
    cam_x = 50
    cam_y = 50

    button_width = 200
    button_height = 60
    button_spacing = 20
    button_x = cam_width + 130
    button_start_y = cam_y

    buttons = [
        Button(button_x, button_start_y, button_width, button_height, "Capture Image"),
        Button(button_x, button_start_y + button_height + button_spacing, button_width, button_height, "Toggle Detection"),
        Button(screen_width - 170, screen_height - 90, 160, 60, "Return Menu")
    ]

    model = YOLO("model/best.pt")
    size_calc = SizeCalculator(focal_length=666)

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cam_width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cam_height)

    detection_active = True

    font = pygame.font.SysFont('Arial', 28)
    small_font = pygame.font.SysFont('Arial', 20)

    capture_message = ""
    capture_message_timer = 0

    defect_detected = False
    defect_detection_timer = 0

    actual_width = 0.0
    actual_height = 0.0

    clock = pygame.time.Clock()
    running = True

    def return_to_menu():
        cap.release()
        main_menu()

    while running:
        mouse_pos = pygame.mouse.get_pos()
        for button in buttons:
            button.is_hovered(mouse_pos)

        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            continue

        display_frame = frame.copy()
        current_frame_defect_detected = False

        if detection_active:
            results = model(frame)

            for result in results:
                for box in result.boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    conf = box.conf[0].cpu().numpy()
                    cls = int(box.cls[0].cpu().numpy())

                    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

                    class_name = model.names[cls]
                    detected_class_name = class_name

                    if class_name.lower() in ["dent", "missing fastener"]:
                        current_frame_defect_detected = True

                        if class_name.lower() == "dent":
                            pixel_width = x2 - x1
                            pixel_height = y2 - y1
                            actual_width, actual_height = size_calc.calculate_actual_size(pixel_width, pixel_height, 1.0)
                        else:
                            actual_width, actual_height = 0.01, 0.01

                        color = (0, 255, 0) if class_name.lower() == "dent" else (0, 0, 255)

                        cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)

                        if class_name.lower() == "dent":
                            size_calc.draw_xy_scales(display_frame, x1, y1, x2, y2, actual_width, actual_height)

                        label = f"{class_name} {conf:.2f}"
                        label_bg_y = y1 - 20 if y1 - 20 > 10 else y1 + 20
                        (label_width, label_height), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                        cv2.rectangle(display_frame, (x1, label_bg_y - label_height - 5),
                                      (x1 + label_width, label_bg_y + 5), color, -1)
                        cv2.putText(display_frame, label, (x1, label_bg_y),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        if current_frame_defect_detected and not defect_detected and sound_loaded:
            try:
                warning_sound.play()
                defect_detected = True
                defect_detection_timer = 30
                print("Defect detected - Playing warning sound!")
            except:
                print("Error playing warning sound")

        if defect_detection_timer > 0:
            defect_detection_timer -= 1
        else:
            defect_detected = False

        pygame_frame = cv2_to_pygame(display_frame)

        screen.fill(BG_COLOR)

        screen.blit(pygame_frame, (cam_x, cam_y))

        for button in buttons:
            button.draw(screen)

        detection_status = "ACTIVE" if detection_active else "INACTIVE"
        defect_status = "DETECTED" if current_frame_defect_detected else "NOT DETECTED"
        status_text = f"Detection: {detection_status} | Defect: {defect_status}"
        status_surface = font.render(status_text, True, BLACK)
        screen.blit(status_surface, (button_x, 400))

        if capture_message_timer > 0:
            message_surface = font.render(capture_message, True, (0, 200, 80))
            screen.blit(message_surface, (button_x, 350))
            capture_message_timer -= 1

        instructions = [
            "Instructions:",
            "- Buttons on the right control the app",
            "- Detection shows dent sizes in mm",
            "- X/Y scales show width/height for dents",
            "- Warning sound plays for any defect",
            "- Green: Dent, Red: Missing Fastener"
        ]

        for i, line in enumerate(instructions):
            text_surface = small_font.render(line, True, GRAY)
            screen.blit(text_surface, (button_x, 430 + i * 24))

        pygame.display.flip()
        clock.tick(30)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                for i, button in enumerate(buttons):
                    if button.is_hovered(mouse_pos):
                        if i == 0:  # Capture Image
                            pre_data = {
                                "aircraft_type": aircraft_data.get("aircraft_type", ""),
                                "ac_reg": aircraft_data.get("ac_reg", ""),
                                "arr_dep": aircraft_data.get("arr_dep", ""),
                                "actual_width": actual_width,
                                "actual_height": actual_height,
                                "detected_class_name": detected_class_name,
                                "display_frame": display_frame.copy()
                            }

                            def back_to_yolo():
                                nonlocal display_frame, actual_width, actual_height, detected_class_name, capture_message, capture_message_timer
                                saved_path = capture_camera_frame(detected_class_name,pre_data["display_frame"], pre_data["actual_width"], pre_data["actual_height"])
                                capture_message = f"Saved: {os.path.basename(saved_path)}"
                                capture_message_timer = 90
                                pyWord.report_writing(
                                    "output/word",
                                    saved_path,
                                    pre_data["actual_width"],
                                    pre_data["actual_height"],
                                    pre_data["aircraft_type"],
                                    pre_data["ac_reg"],
                                    aircraft_data.get("location", ""),
                                    pre_data["arr_dep"],
                                    pre_data["detected_class_name"]
                                )

                            location_input_screen(pre_save_data=pre_data, return_func=back_to_yolo)

                        elif i == 1:  # Toggle Detection
                            detection_active = not detection_active
                            print(f"Detection {'active' if detection_active else 'inactive'}")
                        elif i == 2:  # Return Menu
                            running = False
                            cap.release()
                            main_menu()
                            return

def main_menu():
    pygame.init()

    screen_width = 1280
    screen_height = 720
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Main Menu")

    font = pygame.font.SysFont('Arial', 40, bold=True)

    button_width = 550
    button_height = 70
    button_margin = 30
    top_margin = 130
    left_x = (screen_width - button_width) // 2

    buttons_text = [
        "LIGHTING STRIKE &\nMISSING FASTENERS",
        "BIRD STRIKE",
        "FOREIGN OBJECTIVE DAMAGE",
        "PANEL EROSION",
        "PANEL DENT"
    ]

    buttons = []
    for i, text in enumerate(buttons_text):
        btn = Button(left_x, top_margin + i * (button_height + button_margin), button_width, button_height, text)
        buttons.append(btn)

    exit_button = Button(screen_width - 170, screen_height - 90, 140, 60, "Exit")

    clock = pygame.time.Clock()
    running = True

    while running:
        mouse_pos = pygame.mouse.get_pos()
        for button in buttons:
            button.is_hovered(mouse_pos)
        exit_button.is_hovered(mouse_pos)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN:
                for i, button in enumerate(buttons):
                    if button.is_hovered(mouse_pos):
                        if i == 0:
                            begin()
                            return
                        else:
                            print(f"{button.text} clicked (placeholder)")
                if exit_button.is_hovered(mouse_pos):
                    pygame.quit()
                    sys.exit()

        screen.fill(BG_COLOR)

        title_surface = font.render("Aircraft Inspection System", True, GREEN)
        screen.blit(title_surface, ((screen_width - title_surface.get_width()) // 2, 50))

        for button in buttons:
            button.draw(screen)

        exit_button.draw(screen)

        pygame.display.flip()
        clock.tick(60)

def begin():
    pygame.init()

    screen_width = 1280
    screen_height = 720
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Aircraft Information Input")

    title_font = pygame.font.SysFont('Arial', 48, bold=True)
    label_font = pygame.font.SysFont('Arial', 28)
    button_font = pygame.font.SysFont('Arial', 36)

    # 這裡放預設字串，方便未來修改
    pre_fill_text = {
        "aircraft_type": "B777",
        "ac_reg": "KQC",
        "arr_dep": "HKG - YVR"
    }

    class InputBox:
        def __init__(self, x, y, width, height, label, text=''):
            self.rect = pygame.Rect(x, y, width, height)
            self.color = GREEN
            self.text = text
            self.label = label
            self.active = False
            self.font_size = 34
            self.txt_surface = pygame.font.SysFont('Arial', self.font_size).render(text, True, BLACK)
            self.label_surface = label_font.render(label, True, GREEN)

        def handle_event(self, event):
            if event.type == pygame.MOUSEBUTTONDOWN:
                self.active = self.rect.collidepoint(event.pos)
                self.color = (0, 200, 80) if self.active else GREEN

            if event.type == pygame.KEYDOWN and self.active:
                if event.key == pygame.K_RETURN:
                    return True
                elif event.key == pygame.K_BACKSPACE:
                    self.text = self.text[:-1]
                else:
                    self.text += event.unicode

                txt_len = len(self.text)
                # 動態調整字體大小，最大34，最小10
                self.font_size = max(10, min(34, 34 - txt_len // 5))
                font_dynamic = pygame.font.SysFont('Arial', self.font_size)
                self.txt_surface = font_dynamic.render(self.text, True, BLACK)
            return False

        def update(self):
            width = max(450, self.txt_surface.get_width() + 15)
            self.rect.w = width

        def draw(self, screen):
            screen.blit(self.label_surface, (self.rect.x, self.rect.y - 35))
            pygame.draw.rect(screen, self.color, self.rect, 2, border_radius=6)
            pygame.draw.rect(screen, WHITE, self.rect.inflate(-5, -5), border_radius=4)
            screen.blit(self.txt_surface, (self.rect.x + 8, self.rect.y + 6))

    input_boxes = [
        InputBox(400, 180, 450, 60, "Aircraft Type:", pre_fill_text.get("aircraft_type", "")),
        InputBox(400, 300, 450, 60, "A/C REG:", pre_fill_text.get("ac_reg", "")),
        InputBox(400, 420, 450, 60, "ARR & DEP:", pre_fill_text.get("arr_dep", ""))
    ]

    submit_button = Button(400, 540, 300, 70, "Start Inspection")

    error_message = ""
    running = True
    clock = pygame.time.Clock()
    while running:
        mouse_pos = pygame.mouse.get_pos()
        submit_button.is_hovered(mouse_pos)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            for box in input_boxes:
                box.handle_event(event)

            if event.type == pygame.MOUSEBUTTONDOWN:
                if submit_button.is_hovered(mouse_pos):
                    if any(box.text.strip() == "" for box in input_boxes):
                        error_message = "Please fill all the fields."
                    else:
                        error_message = ""
                        aircraft_data.update({
                            "aircraft_type": input_boxes[0].text.strip(),
                            "ac_reg": input_boxes[1].text.strip(),
                            "arr_dep": input_boxes[2].text.strip(),
                            "location": ""
                        })
                        running = False
                        yolo()
                        return

        for box in input_boxes:
            box.update()

        screen.fill(BG_COLOR)

        title_surface = title_font.render("Aircraft Inspection Information", True, GREEN)
        screen.blit(title_surface, ((screen_width - title_surface.get_width()) // 2, 60))

        for box in input_boxes:
            box.draw(screen)

        submit_button.draw(screen)

        if error_message:
            error_font = pygame.font.SysFont('Arial', 24, bold=True)
            error_surf = error_font.render(error_message, True, ERROR_RED)
            screen.blit(error_surf, (400, 620))

        pygame.display.flip()
        clock.tick(60)

if __name__ == "__main__":
    main_menu()
