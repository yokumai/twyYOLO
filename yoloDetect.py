import pygame
import cv2
import numpy as np
from ultralytics import YOLO
import sys
import pyWord
import os
from datetime import datetime, timedelta, timezone


class SizeCalculator:
    def __init__(self, focal_length=666):
        self.focal_length = focal_length

    def calculate_actual_size(self, pixel_width, pixel_height, distance_estimate=1.0):
        actual_width = (pixel_width * distance_estimate) / self.focal_length
        actual_height = (pixel_height * distance_estimate) / self.focal_length
        return actual_width, actual_height

    def draw_xy_scales(self, image, x1, y1, x2, y2, actual_width, actual_height):
        """Draw X and Y axis scales outside the bounding box"""
        scale_color = (0, 255, 255)  # Yellow
        text_color = (255, 255, 255)  # White
        offset = 15

        # X-axis scale (below bounding box)
        x_scale_y = y2 + offset
        cv2.line(image, (x1, x_scale_y), (x2, x_scale_y), scale_color, 2)

        # X-axis ticks
        x_center = (x1 + x2) // 2
        cv2.line(image, (x1, x_scale_y - 5), (x1, x_scale_y + 5), scale_color, 2)
        cv2.line(image, (x_center, x_scale_y - 5), (x_center, x_scale_y + 5), scale_color, 2)
        cv2.line(image, (x2, x_scale_y - 5), (x2, x_scale_y + 5), scale_color, 2)

        # X-axis labels
        cv2.putText(image, "0", (x1 - 5, x_scale_y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)
        cv2.putText(image, f"{(actual_width / 2) * 1000:.1f}mm", (x_center - 15, x_scale_y + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)
        cv2.putText(image, f"{actual_width * 1000:.1f}mm", (x2 - 15, x_scale_y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4,
                    text_color, 1)

        # Y-axis scale (LEFT of bounding box)
        y_scale_x = x1 - offset
        cv2.line(image, (y_scale_x, y1), (y_scale_x, y2), scale_color, 2)

        # Y-axis ticks (0 at bottom, max at top)
        y_center = (y1 + y2) // 2
        # Bottom tick (0 position)
        cv2.line(image, (y_scale_x - 5, y2), (y_scale_x + 5, y2), scale_color, 2)
        # Center tick
        cv2.line(image, (y_scale_x - 5, y_center), (y_scale_x + 5, y_center), scale_color, 2)
        # Top tick (max position)
        cv2.line(image, (y_scale_x - 5, y1), (y_scale_x + 5, y1), scale_color, 2)

        # Y-axis labels (0 at bottom, max at top)
        # Bottom label (0)
        cv2.putText(image, "0", (y_scale_x - 20, y2 + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)
        # Center label
        cv2.putText(image, f"{(actual_height / 2) * 1000:.1f}mm", (y_scale_x - 45, y_center + 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)
        # Top label (max height)
        cv2.putText(image, f"{actual_height * 1000:.1f}mm", (y_scale_x - 45, y1 + 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)


class Button:
    def __init__(self, x, y, width, height, text, color=(70, 70, 70), hover_color=(100, 100, 100)):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.current_color = color
        self.font = pygame.font.Font(None, 32)

    def draw(self, screen):
        pygame.draw.rect(screen, self.current_color, self.rect, border_radius=8)
        pygame.draw.rect(screen, (200, 200, 200), self.rect, 2, border_radius=8)

        text_surf = self.font.render(self.text, True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def is_hovered(self, pos):
        if self.rect.collidepoint(pos):
            self.current_color = self.hover_color
            return True
        self.current_color = self.color
        return False


def cv2_to_pygame(image):
    """Convert OpenCV image to PyGame surface"""
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    return pygame.image.frombuffer(image.tobytes(), image.shape[1::-1], "RGB")


def capture_camera_frame(display_frame, width, height, save_folder="output/image"):
    if not os.path.exists(save_folder):
        os.makedirs(save_folder)

    # Generate timestamp for filename
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"tend_{width * 1000:.1f}x{height * 1000:.1f}_{timestamp}.jpg"
    filepath = os.path.join(save_folder, filename)

    # Save the frame
    cv2.imwrite(filepath, display_frame)
    # print(f"Camera frame saved: {filepath}")

    return filepath


def begin():
    """Initial screen with text input for aircraft information"""
    pygame.init()

    # Screen dimensions
    screen_width = 1280
    screen_height = 720
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Aircraft Information Input")

    # Colors
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    GRAY = (200, 200, 200)
    LIGHT_BLUE = (173, 216, 230)
    DARK_BLUE = (70, 130, 180)
    BUTTON_COLOR = (70, 130, 180)
    BUTTON_HOVER_COLOR = (100, 150, 200)

    # Fonts
    title_font = pygame.font.SysFont('Arial', 40, bold=True)
    label_font = pygame.font.SysFont('Arial', 28)
    input_font = pygame.font.SysFont('Arial', 32)
    button_font = pygame.font.SysFont('Arial', 32)

    class InputBox:
        def __init__(self, x, y, width, height, label, text=''):
            self.rect = pygame.Rect(x, y, width, height)
            self.color = GRAY
            self.text = text
            self.label = label
            self.active = False
            self.txt_surface = input_font.render(text, True, BLACK)
            self.label_surface = label_font.render(label, True, WHITE)

        def handle_event(self, event):
            if event.type == pygame.MOUSEBUTTONDOWN:
                # If the user clicked on the input_box rect
                if self.rect.collidepoint(event.pos):
                    self.active = True
                else:
                    self.active = False
                # Change the current color of the input box
                self.color = DARK_BLUE if self.active else GRAY

            if event.type == pygame.KEYDOWN:
                if self.active:
                    if event.key == pygame.K_RETURN:
                        return True
                    elif event.key == pygame.K_BACKSPACE:
                        self.text = self.text[:-1]
                    else:
                        # Add the character to the text
                        self.text += event.unicode
                    # Re-render the text
                    self.txt_surface = input_font.render(self.text, True, BLACK)
            return False

        def update(self):
            # Resize the box if the text is too long
            width = max(400, self.txt_surface.get_width() + 10)
            self.rect.w = width

        def draw(self, screen):
            # Draw the label
            screen.blit(self.label_surface, (self.rect.x, self.rect.y - 35))
            # Draw the text input box
            pygame.draw.rect(screen, self.color, self.rect, 2, border_radius=5)
            pygame.draw.rect(screen, WHITE, self.rect.inflate(-4, -4), border_radius=3)
            screen.blit(self.txt_surface, (self.rect.x + 5, self.rect.y + 5))

    class SubmitButton:
        def __init__(self, x, y, width, height, text):
            self.rect = pygame.Rect(x, y, width, height)
            self.text = text
            self.color = BUTTON_COLOR
            self.hover_color = BUTTON_HOVER_COLOR
            self.current_color = BUTTON_COLOR
            self.font = button_font

        def draw(self, screen):
            pygame.draw.rect(screen, self.current_color, self.rect, border_radius=10)
            pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=10)

            text_surf = self.font.render(self.text, True, WHITE)
            text_rect = text_surf.get_rect(center=self.rect.center)
            screen.blit(text_surf, text_rect)

        def is_hovered(self, pos):
            if self.rect.collidepoint(pos):
                self.current_color = self.hover_color
                return True
            self.current_color = self.color
            return False

    # Create input boxes for all required fields
    input_boxes = [
        InputBox(350, 150, 400, 50, "Aircraft Type:"),
        InputBox(350, 250, 400, 50, "A/C REG:"),
        InputBox(350, 350, 400, 50, "ARR & DEP:"),
        InputBox(350, 450, 400, 50, "Location:")
    ]

    # Create submit button
    submit_button = SubmitButton(350, 620, 200, 60, "Start Inspection")

    # Store the input data globally so yolo() can access it
    global aircraft_data
    aircraft_data = {}

    clock = pygame.time.Clock()
    running = True

    while running:
        mouse_pos = pygame.mouse.get_pos()
        submit_button.is_hovered(mouse_pos)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            # Handle input box events
            for box in input_boxes:
                box.handle_event(event)

            # Handle button click
            if event.type == pygame.MOUSEBUTTONDOWN:
                if submit_button.is_hovered(mouse_pos):
                    # Store the input data
                    aircraft_data = {
                        "aircraft_type": input_boxes[0].text,
                        "ac_reg": input_boxes[1].text,
                        "arr_dep": input_boxes[2].text,
                        "location": input_boxes[3].text
                    }

                    # Switch to YOLO screen
                    running = False
                    yolo()
                    return

        # Update input boxes
        for box in input_boxes:
            box.update()

        # Draw everything
        screen.fill((40, 40, 40))  # Dark background

        # Draw title
        title_surface = title_font.render("Aircraft Inspection Information", True, WHITE)
        screen.blit(title_surface, (screen_width // 2 - title_surface.get_width() // 2, 50))

        # Draw input boxes and labels
        for box in input_boxes:
            box.draw(screen)

        # Draw submit button
        submit_button.draw(screen)

        pygame.display.flip()
        clock.tick(60)


# Add this global variable at the top of your file, after imports
aircraft_data = {}



def yolo():
    detected_class_name = ""
    # Initialize PyGame
    pygame.init()

    # Screen dimensions
    screen_width = 1280
    screen_height = 720
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Defect Detection with Size Measurement")

    # Initialize pygame mixer for sound
    pygame.mixer.init()

    # Load warning sound
    try:
        warning_sound = pygame.mixer.Sound('model/warning.wav')
        sound_loaded = True
    except:
        print("Warning: Could not load warning.wav sound file")
        sound_loaded = False

    # Camera feed dimensions
    cam_width = 640
    cam_height = 640
    cam_x = 50
    cam_y = 50

    # Button dimensions
    button_width = 200
    button_height = 60
    button_spacing = 20
    button_x = cam_width + 100
    button_start_y = 100

    # Create buttons
    buttons = [
        Button(button_x, button_start_y, button_width, button_height, "Capture Image"),
        Button(button_x, button_start_y + button_height + button_spacing, button_width, button_height,
               "Toggle Detection"),
        Button(button_x, button_start_y + 2 * (button_height + button_spacing), button_width, button_height, "Exit")
    ]

    # Initialize YOLO model and size calculator
    model = YOLO("model/best.pt")  # Replace with your trained model path
    size_calc = SizeCalculator(focal_length=666)

    # Camera setup
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cam_width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cam_height)

    # Detection state
    detection_active = True

    # Font for info display
    font = pygame.font.Font(None, 28)

    # Capture message variables
    capture_message = ""
    capture_message_timer = 0

    # Defect detection variables
    defect_detected = False
    defect_detection_timer = 0

    # Default values for size calculation
    actual_width = 0.0
    actual_height = 0.0

    clock = pygame.time.Clock()
    running = True

    while running:
        # Update button hover states
        mouse_pos = pygame.mouse.get_pos()
        for button in buttons:
            button.is_hovered(mouse_pos)

        # Read camera frame
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            continue

        # Process frame with YOLO if detection is active
        display_frame = frame.copy()

        # Reset defect detection for this frame
        current_frame_defect_detected = False

        if detection_active:
            results = model(frame)

            for result in results:
                for box in result.boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    conf = box.conf[0].cpu().numpy()
                    cls = int(box.cls[0].cpu().numpy())

                    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

                    # Get class name
                    class_name = model.names[cls]
                    detected_class_name = class_name

                    # Only process "dent" and "missing fastener" objects
                    if class_name.lower() in ["dent", "missing fastener"]:
                        # Set defect detected flag
                        current_frame_defect_detected = True

                        # Calculate dimensions only for "dent"
                        if class_name.lower() == "dent":
                            pixel_width = x2 - x1
                            pixel_height = y2 - y1
                            actual_width, actual_height = size_calc.calculate_actual_size(
                                pixel_width, pixel_height, distance_estimate=1.0
                            )
                        else:
                            # For missing fastener, set default small size
                            actual_width, actual_height = 0.01, 0.01

                        # Draw bounding box with different colors
                        if class_name.lower() == "dent":
                            color = (0, 255, 0)  # Green for dent
                        else:
                            color = (0, 0, 255)  # Red for missing fastener

                        cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)

                        # Draw scales only for dent
                        if class_name.lower() == "dent":
                            size_calc.draw_xy_scales(display_frame, x1, y1, x2, y2, actual_width, actual_height)

                        # Draw label
                        label = f"{class_name} {conf:.2f}"
                        label_bg_y = y1 - 20 if y1 - 20 > 10 else y1 + 20
                        (label_width, label_height), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                        cv2.rectangle(display_frame, (x1, label_bg_y - label_height - 5),
                                      (x1 + label_width, label_bg_y + 5), color, -1)
                        cv2.putText(display_frame, label, (x1, label_bg_y),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        # Play sound if defect is detected and sound wasn't played recently
        if current_frame_defect_detected and not defect_detected and sound_loaded:
            try:
                warning_sound.play()
                defect_detected = True
                defect_detection_timer = 30  # Prevent multiple plays for 1 second (30 frames)
                print("Defect detected - Playing warning sound!")
            except:
                print("Error playing warning sound")

        # Update defect detection state
        if defect_detection_timer > 0:
            defect_detection_timer -= 1
        else:
            defect_detected = False

        # Convert to PyGame surface
        pygame_frame = cv2_to_pygame(display_frame)

        # Clear screen
        screen.fill((40, 40, 40))

        # Draw camera feed
        screen.blit(pygame_frame, (cam_x, cam_y))

        # Draw buttons
        for button in buttons:
            button.draw(screen)

        # Draw info text
        detection_status = "ACTIVE" if detection_active else "INACTIVE"
        defect_status = "DETECTED" if current_frame_defect_detected else "NOT DETECTED"
        status_text = f"Detection: {detection_status} | Defect: {defect_status}"
        status_surface = font.render(status_text, True, (255, 255, 255))
        screen.blit(status_surface, (button_x, 400))

        # Draw capture message
        if capture_message_timer > 0:
            message_surface = font.render(capture_message, True, (0, 255, 0))
            screen.blit(message_surface, (button_x, 350))
            capture_message_timer -= 1

        # Draw instructions
        instructions = [
            "Instructions:",
            "- Buttons on the right control the app",
            "- Detection shows dent sizes in mm",
            "- X/Y scales show width/height for dents",
            "- Warning sound plays for any defect",
            "- Green: Dent, Red: Missing Fastener"
        ]

        for i, line in enumerate(instructions):
            text_surface = font.render(line, True, (200, 200, 200))
            screen.blit(text_surface, (button_x, 450 + i * 30))

        pygame.display.flip()
        clock.tick(30)

        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()

                # Check button clicks
                for i, button in enumerate(buttons):
                    if button.is_hovered(mouse_pos):
                        if i == 0:  # Capture Image
                            saved_path = capture_camera_frame(display_frame, actual_width, actual_height)
                            capture_message = f"Saved: {os.path.basename(saved_path)}"
                            capture_message_timer = 90  # Show for 3 seconds
                            pyWord.report_writing("output\word", saved_path, actual_width, actual_height,aircraft_data["aircraft_type"],aircraft_data["ac_reg"],aircraft_data["location"],aircraft_data["arr_dep"],detected_class_name)
                        elif i == 1:  # Toggle Detection
                            detection_active = not detection_active
                            print(f"Detection {'active' if detection_active else 'inactive'}")
                        elif i == 2:  # Exit
                            running = False

    # Cleanup
    cap.release()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    begin()