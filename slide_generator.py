import re
import os
import uuid
from googleapiclient.discovery import build

# Theme Configurations
THEMES = {
    'mckinsey': {
        'primary_dark': '#0F172A',      # Slate Dark
        'secondary_dark': '#334155',    # Slate Gray
        'expert_accent': '#0369A1',     # Sky Blue
        'dev_accent': '#0D9488',        # Teal
        'bg': '#F1F5F9',                # Cool Light Slate
        'card_bg': '#FFFFFF',
        'card_border': '#E2E8F0',
        'section_text': '#FFFFFF',
        'font_header': 'Poppins',
        'font_body': 'Lato',
        'has_card_shadow': True,
        'card_border_weight': 1,
        'card_top_accent_height': 6
    },
    'academic': {
        'primary_dark': '#111827',      # Pure dark grey
        'secondary_dark': '#4B5563',    # Cool grey
        'expert_accent': '#1E3A8A',     # Deep navy blue
        'dev_accent': '#065F46',        # Forest green
        'bg': '#FFFFFF',                # Clean white
        'card_bg': '#FFFFFF',
        'card_border': '#E5E7EB',
        'section_text': '#FFFFFF',
        'font_header': 'Georgia',       # Scholarly Serif
        'font_body': 'Lato',
        'has_card_shadow': False,       # No drop shadow for academic clarity
        'card_border_weight': 1,
        'card_top_accent_height': 0     # No thick accent line at the top
    },
    'editorial': {
        'primary_dark': '#1C1917',      # Dark Espresso
        'secondary_dark': '#57534E',    # Muted stone
        'expert_accent': '#C2410C',     # Terracotta accent
        'dev_accent': '#15803D',        # Deep olive
        'bg': '#FAF9F6',                # Soft Cream
        'card_bg': '#FAF9F6',
        'card_border': '#FAF9F6',       # Borderless flat layout
        'section_text': '#FAF9F6',
        'font_header': 'Playfair Display', # Premium Editorial Serif
        'font_body': 'Lato',
        'has_card_shadow': False,
        'card_border_weight': 0,
        'card_top_accent_height': 3     # Very thin elegant line
    },
    'tech': {
        'primary_dark': '#FFFFFF',      # White text for dark mode
        'secondary_dark': '#94A3B8',    # Light blue-grey subtext
        'expert_accent': '#2563EB',     # Electric blue
        'dev_accent': '#7C3AED',        # Neon purple
        'bg': '#0F172A',                # Slate dark-mode background
        'card_bg': '#1E293B',           # Slightly lighter panel
        'card_border': '#334155',
        'section_text': '#FFFFFF',
        'font_header': 'Montserrat',    # Modern geometric
        'font_body': 'Inter',           # High readability sans-serif
        'has_card_shadow': False,
        'card_border_weight': 1,
        'card_top_accent_height': 4
    },
    'zen': {
        'primary_dark': '#111827',
        'secondary_dark': '#4B5563',
        'expert_accent': '#111827',
        'dev_accent': '#4B5563',
        'bg': '#FFFFFF',
        'card_bg': '#FFFFFF',
        'card_border': '#FFFFFF',       # Completely flat borderless
        'section_text': '#FFFFFF',
        'font_header': 'Open Sans',
        'font_body': 'Open Sans',
        'has_card_shadow': False,
        'card_border_weight': 0,
        'card_top_accent_height': 0
    }
}

# Icons8 CDN Mapping
ICON_MAPPING_EXPERT = ['microscope', 'calculator', 'shield', 'support', 'idea']
ICON_MAPPING_DEV = ['server', 'checkmark', 'code-fork', 'bug', 'checked']
ICON_DEFAULT = 'star-filled'

# Slides Dimensions (16:9 Standard widescreen in Points)
SLIDE_WIDTH = 720
SLIDE_HEIGHT = 405

def hex_to_rgb(hex_str):
    """Converts hex string (e.g. #0F172A) to RGB float dictionary for Google Slides API."""
    hex_str = hex_str.lstrip('#')
    r = int(hex_str[0:2], 16) / 255.0
    g = int(hex_str[2:4], 16) / 255.0
    b = int(hex_str[4:6], 16) / 255.0
    return {'red': r, 'green': g, 'blue': b}

def get_icon_url(icon_name, color_hex):
    """Generates an Icons8 CDN URL for a recolored icon."""
    clean_hex = color_hex.lstrip('#')
    return f"https://img.icons8.com/ios-filled/100/{clean_hex}/{icon_name}.png"

def parse_markdown(markdown_text):
    """Parses custom Markdown slide format into structured dictionaries."""
    slides_raw = markdown_text.split('\n---')
    slides = []
    
    for slide_raw in slides_raw:
        slide_raw = slide_raw.strip()
        if not slide_raw:
            continue
            
        lines = slide_raw.split('\n')
        slide_title = "Untitled Slide"
        layout = "standard"
        subtitle_lines = []
        cards = []
        current_card = None
        last_bullet = None
        
        # Parse lines
        for line in lines:
            line_str = line.strip()
            if not line_str:
                continue
                
            # Slide Title
            if line_str.startswith('# '):
                slide_title = line_str[2:].strip()
                continue
                
            # Layout annotation
            layout_match = re.search(r'<!--\s*layout:\s*(\S+)\s*-->', line_str)
            if layout_match:
                layout = layout_match.group(1).lower()
                continue
                
            # Title slide subtitle
            if layout == 'title':
                subtitle_lines.append(line_str)
                continue
                
            # Card section header
            if line_str.startswith('## '):
                card_title = line_str[3:].strip()
                card_type = 'standard'
                # Initialize a new card
                current_card = {
                    'title': card_title,
                    'type': card_type,
                    'bullets': []
                }
                cards.append(current_card)
                continue
                
            # Card type annotation
            card_type_match = re.search(r'<!--\s*card:\s*(\S+)\s*-->', line_str)
            if card_type_match and current_card:
                current_card['type'] = card_type_match.group(1).lower()
                continue
                
            # Bullet point parsing
            if line_str.startswith('- '):
                bullet_match = re.match(r'^\s*-\s+\*\*(.*?)\*\*[\s:]*(.*)', line_str)
                if bullet_match:
                    b_title = bullet_match.group(1).strip()
                    b_body = bullet_match.group(2).strip()
                else:
                    b_title = ""
                    b_body = line_str[2:].strip()
                
                bullet_item = {
                    'title': b_title,
                    'body': b_body
                }
                
                if current_card:
                    current_card['bullets'].append(bullet_item)
                else:
                    # Slide level bullets (for standard layouts)
                    if not cards:
                        cards.append({
                            'title': '',
                            'type': 'standard',
                            'bullets': []
                        })
                    cards[0]['bullets'].append(bullet_item)
                    
                last_bullet = bullet_item
            else:
                # If the line doesn't match any slide structures, it is a continuation of the last bullet
                if last_bullet is not None:
                    if last_bullet['body']:
                        last_bullet['body'] = last_bullet['body'] + " " + line_str
                    else:
                        last_bullet['body'] = line_str
                    
        # Construct subtitle
        subtitle = " ".join(subtitle_lines) if subtitle_lines else ""
        
        slides.append({
            'title': slide_title,
            'layout': layout,
            'subtitle': subtitle,
            'cards': cards
        })
        
    return slides

class SlideDeckBuilder:
    def __init__(self, service, theme_name='mckinsey'):
        self.service = service
        self.requests = []
        # Fallback to mckinsey if theme_name not recognized
        self.theme = THEMES.get(theme_name.lower(), THEMES['mckinsey'])
        
    def add_request(self, req):
        self.requests.append(req)
        
    def apply_batch(self, presentation_id):
        if not self.requests:
            return
        body = {'requests': self.requests}
        self.service.presentations().batchUpdate(
            presentationId=presentation_id, body=body
        ).execute()
        self.requests = []

    def set_slide_background(self, slide_id, color_hex):
        """Sets the solid color background of a slide."""
        self.add_request({
            'updatePageProperties': {
                'objectId': slide_id,
                'pageProperties': {
                    'pageBackgroundFill': {
                        'solidFill': {
                            'color': {'rgbColor': hex_to_rgb(color_hex)}
                        }
                    }
                },
                'fields': 'pageBackgroundFill.solidFill.color'
            }
        })

    def create_left_bordered_title(self, slide_id, title_text, accent_color_hex):
        """Creates the premium left-bordered headline structure from style.md."""
        accent_line_id = str(uuid.uuid4())
        title_box_id = str(uuid.uuid4())
        
        x_start = 36  # 0.5" margin
        y_start = 36  # 0.5" margin
        accent_width = 6
        accent_height = 58
        gap = 10
        
        # 1. Accent vertical line shape (drawn only if theme defines a top/accent height or style)
        has_accent_bar = self.theme['card_top_accent_height'] > 0 or self.theme['card_border_weight'] > 0
        
        if has_accent_bar:
            self.add_request({
                'createShape': {
                    'objectId': accent_line_id,
                    'elementProperties': {
                        'pageObjectId': slide_id,
                        'size': {
                            'width': {'magnitude': accent_width, 'unit': 'PT'},
                            'height': {'magnitude': accent_height, 'unit': 'PT'}
                        },
                        'transform': {
                            'scaleX': 1, 'scaleY': 1,
                            'translateX': x_start, 'translateY': y_start,
                            'unit': 'PT'
                        }
                    },
                    'shapeType': 'RECTANGLE'
                }
            })
            self.add_request({
                'updateShapeProperties': {
                    'objectId': accent_line_id,
                    'shapeProperties': {
                        'shapeBackgroundFill': {
                            'solidFill': {
                                'color': {'rgbColor': hex_to_rgb(accent_color_hex)}
                            }
                        },
                        'outline': {'propertyState': 'NOT_RENDERED'}
                    },
                    'fields': 'shapeBackgroundFill.solidFill.color,outline'
                }
            })
            title_x = x_start + accent_width + gap
            title_w = SLIDE_WIDTH - x_start * 2 - accent_width - gap
        else:
            title_x = x_start
            title_w = SLIDE_WIDTH - x_start * 2
        
        # 2. Title Text Box
        self.add_request({
            'createShape': {
                'objectId': title_box_id,
                'elementProperties': {
                    'pageObjectId': slide_id,
                    'size': {
                        'width': {'magnitude': title_w, 'unit': 'PT'},
                        'height': {'magnitude': accent_height, 'unit': 'PT'}
                    },
                    'transform': {
                        'scaleX': 1, 'scaleY': 1,
                        'translateX': title_x, 'translateY': y_start,
                        'unit': 'PT'
                    }
                },
                'shapeType': 'TEXT_BOX'
            }
        })
        self.add_request({
            'updateShapeProperties': {
                'objectId': title_box_id,
                'shapeProperties': {
                    'contentAlignment': 'MIDDLE'
                },
                'fields': 'contentAlignment'
            }
        })
        self.add_request({
            'insertText': {
                'objectId': title_box_id,
                'text': title_text,
                'insertionIndex': 0
            }
        })
        self.add_request({
            'updateTextStyle': {
                'objectId': title_box_id,
                'textRange': {'type': 'ALL'},
                'style': {
                    'fontFamily': self.theme['font_header'],
                    'fontSize': {'magnitude': 26, 'unit': 'PT'},
                    'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(self.theme['primary_dark'])}},
                    'bold': True
                },
                'fields': 'fontFamily,fontSize,foregroundColor,bold'
            }
        })

    def draw_card(self, slide_id, x, y, width, height, accent_color, has_shadow):
        """Draws a rounded card container with soft border, shadow, and top accent line."""
        card_base_id = str(uuid.uuid4())
        card_accent_id = str(uuid.uuid4())
        
        # Rounded Rectangle Card Base
        self.add_request({
            'createShape': {
                'objectId': card_base_id,
                'elementProperties': {
                    'pageObjectId': slide_id,
                    'size': {
                        'width': {'magnitude': width, 'unit': 'PT'},
                        'height': {'magnitude': height, 'unit': 'PT'}
                    },
                    'transform': {
                        'scaleX': 1, 'scaleY': 1,
                        'translateX': x, 'translateY': y,
                        'unit': 'PT'
                    }
                },
                'shapeType': 'ROUND_RECTANGLE'
            }
        })
        
        border_weight = self.theme['card_border_weight']
        border_color = self.theme['card_border'] if border_weight > 0 else self.theme['card_bg']
        
        self.add_request({
            'updateShapeProperties': {
                'objectId': card_base_id,
                'shapeProperties': {
                    'shapeBackgroundFill': {
                        'solidFill': {'color': {'rgbColor': hex_to_rgb(self.theme['card_bg'])}}
                    },
                    'outline': {
                        'outlineFill': {'solidFill': {'color': {'rgbColor': hex_to_rgb(border_color)}}},
                        'weight': {'magnitude': border_weight, 'unit': 'PT'}
                    },
                    'shadow': {
                        'type': 'OUTER',
                        'alignment': 'BOTTOM_LEFT',
                        'color': {'rgbColor': {'red': 0, 'green': 0, 'blue': 0}},
                        'alpha': 0.08,
                        'blurRadius': {'magnitude': 8, 'unit': 'PT'},
                        'transform': {
                            'scaleX': 1, 'scaleY': 1,
                            'translateX': 0, 'translateY': 3,
                            'unit': 'PT'
                        }
                    } if has_shadow else None
                },
                'fields': 'shapeBackgroundFill.solidFill.color,outline,shadow'
            }
        })
        
        # Thick top accent line (drawn only if accent height > 0)
        accent_h = self.theme['card_top_accent_height']
        if accent_h > 0:
            self.add_request({
                'createShape': {
                    'objectId': card_accent_id,
                    'elementProperties': {
                        'pageObjectId': slide_id,
                        'size': {
                            'width': {'magnitude': width, 'unit': 'PT'},
                            'height': {'magnitude': accent_h, 'unit': 'PT'}
                        },
                        'transform': {
                            'scaleX': 1, 'scaleY': 1,
                            'translateX': x, 'translateY': y,
                            'unit': 'PT'
                        }
                    },
                    'shapeType': 'RECTANGLE'
                }
            })
            self.add_request({
                'updateShapeProperties': {
                    'objectId': card_accent_id,
                    'shapeProperties': {
                        'shapeBackgroundFill': {
                            'solidFill': {'color': {'rgbColor': hex_to_rgb(accent_color)}}
                        },
                        'outline': {'propertyState': 'NOT_RENDERED'}
                    },
                    'fields': 'shapeBackgroundFill.solidFill.color,outline'
                }
            })

    def add_card_content(self, slide_id, x, y, width, height, title, subtitle, bullets, accent_color, icon_list):
        """Populates rounded cards with titles, subtitles, and icon-based bullet columns."""
        title_box_id = str(uuid.uuid4())
        text_y_offset = y + 16
        
        self.add_request({
            'createShape': {
                'objectId': title_box_id,
                'elementProperties': {
                    'pageObjectId': slide_id,
                    'size': {
                        'width': {'magnitude': width - 32, 'unit': 'PT'},
                        'height': {'magnitude': 50, 'unit': 'PT'}
                    },
                    'transform': {
                        'scaleX': 1, 'scaleY': 1,
                        'translateX': x + 16, 'translateY': text_y_offset,
                        'unit': 'PT'
                    }
                },
                'shapeType': 'TEXT_BOX'
            }
        })
        
        card_header_text = f"{title}\n{subtitle.upper()}" if title else subtitle.upper()
        self.add_request({
            'insertText': {
                'objectId': title_box_id,
                'text': card_header_text,
                'insertionIndex': 0
            }
        })
        
        if title:
            title_len = len(title)
            # Style Card Title
            if title_len > 0:
                self.add_request({
                    'updateTextStyle': {
                        'objectId': title_box_id,
                        'textRange': {'type': 'FIXED_RANGE', 'startIndex': 0, 'endIndex': title_len},
                        'style': {
                            'fontFamily': self.theme['font_header'],
                            'fontSize': {'magnitude': 18, 'unit': 'PT'},
                            'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(self.theme['primary_dark'])}},
                            'bold': True
                        },
                        'fields': 'fontFamily,fontSize,foregroundColor,bold'
                    }
                })
            # Style Card Subtitle
            if len(card_header_text) > title_len + 1:
                self.add_request({
                    'updateTextStyle': {
                        'objectId': title_box_id,
                        'textRange': {'type': 'FIXED_RANGE', 'startIndex': title_len + 1, 'endIndex': len(card_header_text)},
                        'style': {
                            'fontFamily': self.theme['font_body'],
                            'fontSize': {'magnitude': 9, 'unit': 'PT'},
                            'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(accent_color)}},
                            'bold': True
                        },
                        'fields': 'fontFamily,fontSize,foregroundColor,bold'
                    }
                })
        else:
            self.add_request({
                'updateTextStyle': {
                    'objectId': title_box_id,
                    'textRange': {'type': 'ALL'},
                    'style': {
                        'fontFamily': self.theme['font_body'],
                        'fontSize': {'magnitude': 10, 'unit': 'PT'},
                        'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(accent_color)}},
                        'bold': True
                    },
                    'fields': 'fontFamily,fontSize,foregroundColor,bold'
                }
            })
            
        # Row layout calculations for bullets
        row_y_start = text_y_offset + 55
        row_height = 54
        
        for idx, b in enumerate(bullets[:3]):  # Max 3 bullets per card to avoid overflow
            row_y = row_y_start + (idx * row_height)
            
            # Fetch corresponding icon
            icon_name = icon_list[idx] if idx < len(icon_list) else ICON_DEFAULT
            icon_url = get_icon_url(icon_name, accent_color)
            
            # 1. Create Image element (Icon) - only if theme has accent height > 0 (suppress icons in pure Zen mode for strict minimalism)
            draw_icon = self.theme['card_top_accent_height'] > 0
            
            if draw_icon:
                icon_id = str(uuid.uuid4())
                self.add_request({
                    'createImage': {
                        'objectId': icon_id,
                        'url': icon_url,
                        'elementProperties': {
                            'pageObjectId': slide_id,
                            'size': {
                                'width': {'magnitude': 22, 'unit': 'PT'},
                                'height': {'magnitude': 22, 'unit': 'PT'}
                            },
                            'transform': {
                                'scaleX': 1, 'scaleY': 1,
                                'translateX': x + 16, 'translateY': row_y + 2,
                                'unit': 'PT'
                            }
                        }
                    }
                })
                bullet_x = x + 44
                bullet_w = width - 56
            else:
                bullet_x = x + 16
                bullet_w = width - 32
            
            # 2. Create Text box next to the icon
            bullet_box_id = str(uuid.uuid4())
            self.add_request({
                'createShape': {
                    'objectId': bullet_box_id,
                    'elementProperties': {
                        'pageObjectId': slide_id,
                        'size': {
                            'width': {'magnitude': bullet_w, 'unit': 'PT'},
                            'height': {'magnitude': row_height - 6, 'unit': 'PT'}
                        },
                        'transform': {
                            'scaleX': 1, 'scaleY': 1,
                            'translateX': bullet_x, 'translateY': row_y,
                            'unit': 'PT'
                        }
                    },
                    'shapeType': 'TEXT_BOX'
                }
            })
            
            bullet_box_text = f"{b['title']}\n{b['body']}" if b['title'] else b['body']
            self.add_request({
                'insertText': {
                    'objectId': bullet_box_id,
                    'text': bullet_box_text,
                    'insertionIndex': 0
                }
            })
            
            # Formatting line spacing for breathable paragraphs
            self.add_request({
                'updateParagraphStyle': {
                    'objectId': bullet_box_id,
                    'textRange': {'type': 'ALL'},
                    'style': {
                        'lineSpacing': 115
                    },
                    'fields': 'lineSpacing'
                }
            })
            
            if b['title']:
                title_end = len(b['title'])
                # Style bullet header
                if title_end > 0:
                    self.add_request({
                        'updateTextStyle': {
                            'objectId': bullet_box_id,
                            'textRange': {'type': 'FIXED_RANGE', 'startIndex': 0, 'endIndex': title_end},
                            'style': {
                                'fontFamily': self.theme['font_body'],
                                'fontSize': {'magnitude': 12, 'unit': 'PT'},
                                'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(self.theme['primary_dark'])}},
                                'bold': True
                            },
                            'fields': 'fontFamily,fontSize,foregroundColor,bold'
                        }
                    })
                # Style bullet description
                if len(bullet_box_text) > title_end + 1:
                    self.add_request({
                        'updateTextStyle': {
                            'objectId': bullet_box_id,
                            'textRange': {'type': 'FIXED_RANGE', 'startIndex': title_end + 1, 'endIndex': len(bullet_box_text)},
                            'style': {
                                'fontFamily': self.theme['font_body'],
                                'fontSize': {'magnitude': 10, 'unit': 'PT'},
                                'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(self.theme['secondary_dark'])}},
                                'bold': False
                            },
                            'fields': 'fontFamily,fontSize,foregroundColor,bold'
                        }
                    })
            else:
                self.add_request({
                    'updateTextStyle': {
                        'objectId': bullet_box_id,
                        'textRange': {'type': 'ALL'},
                        'style': {
                            'fontFamily': self.theme['font_body'],
                            'fontSize': {'magnitude': 11, 'unit': 'PT'},
                            'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(self.theme['secondary_dark'])}},
                            'bold': False
                        },
                        'fields': 'fontFamily,fontSize,foregroundColor,bold'
                    }
                })

    def create_title_slide(self, slide_id, title_text, subtitle_text):
        """Creates a gorgeous title slide matching the selected theme."""
        self.set_slide_background(slide_id, self.theme['bg'])
        
        accent_id = str(uuid.uuid4())
        title_box_id = str(uuid.uuid4())
        
        # Subtle left border style accent for the title slide (if theme has accents)
        has_accent = self.theme['card_top_accent_height'] > 0
        if has_accent:
            self.add_request({
                'createShape': {
                    'objectId': accent_id,
                    'elementProperties': {
                        'pageObjectId': slide_id,
                        'size': {
                            'width': {'magnitude': 8, 'unit': 'PT'},
                            'height': {'magnitude': 140, 'unit': 'PT'}
                        },
                        'transform': {
                            'scaleX': 1, 'scaleY': 1,
                            'translateX': 80, 'translateY': 120,
                            'unit': 'PT'
                        }
                    },
                    'shapeType': 'RECTANGLE'
                }
            })
            self.add_request({
                'updateShapeProperties': {
                    'objectId': accent_id,
                    'shapeProperties': {
                        'shapeBackgroundFill': {
                            'solidFill': {'color': {'rgbColor': hex_to_rgb(self.theme['expert_accent'])}}
                        },
                        'outline': {'propertyState': 'NOT_RENDERED'}
                    },
                    'fields': 'shapeBackgroundFill.solidFill.color,outline'
                }
            })
            title_x = 105
            title_w = 500
        else:
            title_x = 80
            title_w = 560
        
        # Title & Subtitle box
        self.add_request({
            'createShape': {
                'objectId': title_box_id,
                'elementProperties': {
                    'pageObjectId': slide_id,
                    'size': {
                        'width': {'magnitude': title_w, 'unit': 'PT'},
                        'height': {'magnitude': 180, 'unit': 'PT'}
                    },
                    'transform': {
                        'scaleX': 1, 'scaleY': 1,
                        'translateX': title_x, 'translateY': 110,
                        'unit': 'PT'
                    }
                },
                'shapeType': 'TEXT_BOX'
            }
        })
        
        full_text = f"{title_text}\n\n{subtitle_text}" if subtitle_text else title_text
        self.add_request({
            'insertText': {
                'objectId': title_box_id,
                'text': full_text,
                'insertionIndex': 0
            }
        })
        
        # Formatting
        title_len = len(title_text)
        # Style Title
        if title_len > 0:
            self.add_request({
                'updateTextStyle': {
                    'objectId': title_box_id,
                    'textRange': {'type': 'FIXED_RANGE', 'startIndex': 0, 'endIndex': title_len},
                    'style': {
                        'fontFamily': self.theme['font_header'],
                        'fontSize': {'magnitude': 36, 'unit': 'PT'},
                        'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(self.theme['primary_dark'])}},
                        'bold': True
                    },
                    'fields': 'fontFamily,fontSize,foregroundColor,bold'
                }
            })
        
        if subtitle_text and len(full_text) > title_len + 2:
            # Style Subtitle
            self.add_request({
                'updateTextStyle': {
                    'objectId': title_box_id,
                    'textRange': {'type': 'FIXED_RANGE', 'startIndex': title_len + 2, 'endIndex': len(full_text)},
                    'style': {
                        'fontFamily': self.theme['font_body'],
                        'fontSize': {'magnitude': 16, 'unit': 'PT'},
                        'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(self.theme['secondary_dark'])}},
                        'bold': False
                    },
                    'fields': 'fontFamily,fontSize,foregroundColor,bold'
                }
            })

    def create_section_slide(self, slide_id, title_text):
        """Creates an elegant full-colored section divider slide matching the theme's expert accent."""
        self.set_slide_background(slide_id, self.theme['expert_accent'])
        
        title_box_id = str(uuid.uuid4())
        self.add_request({
            'createShape': {
                'objectId': title_box_id,
                'elementProperties': {
                    'pageObjectId': slide_id,
                    'size': {
                        'width': {'magnitude': 600, 'unit': 'PT'},
                        'height': {'magnitude': 200, 'unit': 'PT'}
                    },
                    'transform': {
                        'scaleX': 1, 'scaleY': 1,
                        'translateX': 60, 'translateY': 130,
                        'unit': 'PT'
                    }
                },
                'shapeType': 'TEXT_BOX'
            }
        })
        self.add_request({
            'insertText': {
                'objectId': title_box_id,
                'text': title_text,
                'insertionIndex': 0
            }
        })
        self.add_request({
            'updateTextStyle': {
                'objectId': title_box_id,
                'textRange': {'type': 'ALL'},
                'style': {
                    'fontFamily': self.theme['font_header'],
                    'fontSize': {'magnitude': 40, 'unit': 'PT'},
                    'foregroundColor': {'opaqueColor': {'rgbColor': hex_to_rgb(self.theme['section_text'])}},
                    'bold': True
                },
                'fields': 'fontFamily,fontSize,foregroundColor,bold'
            }
        })

    def generate(self, parsed_slides, presentation_id):
        """Executes API requests to populate the presentation with gorgeous slides."""
        # Retrieve default slide IDs first to delete or replace them
        presentation = self.service.presentations().get(presentationId=presentation_id).execute()
        existing_slides = presentation.get('slides', [])
        
        # 1. Create all our custom slides
        created_slide_ids = []
        for idx, slide_data in enumerate(parsed_slides):
            slide_id = f"slide_{idx}_{str(uuid.uuid4())[:8]}"
            self.add_request({
                'createSlide': {
                    'objectId': slide_id,
                    'insertionIndex': idx
                }
            })
            created_slide_ids.append((slide_id, slide_data))
            
        # Apply creation batch so we have slide handles
        self.apply_batch(presentation_id)
        
        # 2. Build layouts and styles for each slide
        for slide_id, s in created_slide_ids:
            layout = s['layout']
            
            if layout == 'title':
                self.create_title_slide(slide_id, s['title'], s['subtitle'])
                
            elif layout == 'section':
                self.create_section_slide(slide_id, s['title'])
                
            elif layout == 'twin-cards':
                self.set_slide_background(slide_id, self.theme['bg'])
                self.create_left_bordered_title(slide_id, s['title'], self.theme['expert_accent'])
                
                # We expect exactly 2 cards for 'twin-cards' layout
                cards = s['cards'][:2]
                card_w = 310
                card_h = 260
                y_pos = 110
                
                # Card 1 (Left: Expert)
                if len(cards) > 0:
                    c1 = cards[0]
                    x_pos = 36
                    self.draw_card(slide_id, x_pos, y_pos, card_w, card_h, self.theme['expert_accent'], self.theme['has_card_shadow'])
                    self.add_card_content(slide_id, x_pos, y_pos, card_w, card_h, 
                                          c1['title'], "Domain Expert Context", c1['bullets'], 
                                          self.theme['expert_accent'], ICON_MAPPING_EXPERT)
                
                # Card 2 (Right: Developer)
                if len(cards) > 1:
                    c2 = cards[1]
                    x_pos = 374
                    self.draw_card(slide_id, x_pos, y_pos, card_w, card_h, self.theme['dev_accent'], self.theme['has_card_shadow'])
                    self.add_card_content(slide_id, x_pos, y_pos, card_w, card_h, 
                                          c2['title'], "Engineering Context", c2['bullets'], 
                                          self.theme['dev_accent'], ICON_MAPPING_DEV)
                
            else:  # 'standard' or other layouts
                self.set_slide_background(slide_id, self.theme['bg'])
                self.create_left_bordered_title(slide_id, s['title'], self.theme['expert_accent'])
                
                # Wide Single Content Card
                card_w = 648
                card_h = 260
                x_pos = 36
                y_pos = 110
                
                # Extract slide-level bullets
                bullets = []
                if s['cards']:
                    bullets = s['cards'][0]['bullets']
                
                self.draw_card(slide_id, x_pos, y_pos, card_w, card_h, self.theme['expert_accent'], self.theme['has_card_shadow'])
                self.add_card_content(slide_id, x_pos, y_pos, card_w, card_h, 
                                      s['title'], "Key Takeaways", bullets, 
                                      self.theme['expert_accent'], ICON_MAPPING_EXPERT)
                
        # Apply the styling batch
        self.apply_batch(presentation_id)
        
        # 3. Clean up the default empty template slide(s) that were there initially
        delete_reqs = []
        for slide in existing_slides:
            delete_reqs.append({'deleteObject': {'objectId': slide['objectId']}})
        
        if delete_reqs:
            self.service.presentations().batchUpdate(
                presentationId=presentation_id, body={'requests': delete_reqs}
            ).execute()
            
        return f"https://docs.google.com/presentation/d/{presentation_id}/edit"
