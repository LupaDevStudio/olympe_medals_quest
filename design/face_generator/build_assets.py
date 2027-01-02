"""
Draw the layers of the portraits of the athletes.

All the parts of the faces are described here as vector shapes, and exported in
`src/portraits/layers.json`. The layers in gray levels are colored by the generator: the gray 128
becomes the color chosen, the darker levels its shadows and the lighter levels its highlights.

Launch it from the root folder with `python design/face_generator/build_assets.py`.
"""

###############
### Imports ###
###############

### Python imports ###

import json
import re
from xml.etree import ElementTree

#################
### Constants ###
#################

# Width of the drawings
SIZE = 400
PATH_EXPORT = "src/portraits/layers.json"

# Gray levels
LINE = "#303030"
DARK = "#4c4c4c"
SHADOW = "#646464"
BASE = "#808080"
LIGHT = "#a4a4a4"
SHINE = "#c4c4c4"

### Heads ###

CRANIUM = "M126 192 C120 112 158 86 200 86 C242 86 280 112 274 192 "
HEADS = {
    "oval": "C272 236 250 272 221 289 Q200 299 179 289 C150 272 128 236 126 192 Z",
    "square": "C275 232 270 254 253 271 L227 291 Q200 300 173 291 L147 271 C130 254 125 232 126 192 Z",
    "round": "C276 250 244 293 200 293 C156 293 124 250 126 192 Z",
    "heart": "C271 228 246 264 214 291 Q200 300 186 291 C154 264 129 228 126 192 Z",
    "long": "C273 242 254 280 224 299 Q200 309 176 299 C146 280 127 242 126 192 Z",
}

### Eyes ###

# Each shape is described for the right eye of the image: outline of the eye, line of the upper
# eyelid, additional lines, radius of the iris
EYES = {
    "almond": (
        "M217 209 C222 196 247 192 257 203 C252 217 226 221 217 209 Z",
        "M214 211 C221 193 249 189 261 202", "M225 192 C235 186 247 187 254 191", 10.5),
    "round": (
        "M218 207 C221 191 251 190 255 206 C252 221 223 222 218 207 Z",
        "M215 208 C219 187 253 186 259 205", "M224 187 C233 181 245 181 252 185", 11.5),
    "narrow": (
        "M217 208 C226 199 247 198 257 205 C250 215 227 217 217 208 Z",
        "M214 209 C225 196 249 195 261 204", "M223 196 C234 190 246 190 255 195", 9.5),
    "hooded": (
        "M218 209 C219 199 252 196 257 206 C251 218 225 219 218 209 Z",
        "M214 209 C217 196 254 192 260 206", "M217 198 C228 188 248 187 259 198", 10.5),
    "monolid": (
        "M218 210 C225 199 246 196 258 202 C252 215 228 219 218 210 Z",
        "M213 213 C223 196 247 192 262 199", "", 10),
    "downturned": (
        "M217 205 C223 194 247 193 256 209 C248 219 224 219 217 205 Z",
        "M214 205 C222 190 249 189 260 211", "M224 189 C234 183 246 185 254 192", 10.5),
}

LASHES = "M255 199 Q264 197 268 190 M257 203 Q266 203 272 198 M250 194 Q258 190 261 184"

EYEBROWS = {
    "straight": "M213 180 C228 173 246 172 263 177 C247 176 230 180 215 187 Z",
    "arched": "M213 183 C225 170 244 164 264 178 C246 171 229 177 215 189 Z",
    "thick": "M211 178 C226 168 247 167 265 177 C248 178 230 180 213 190 Z",
    "thin": "M215 180 C228 171 246 169 262 177 C246 173 230 176 216 184 Z",
    "angled": "M212 187 C226 178 244 167 266 170 C248 174 231 184 215 194 Z",
    "soft": "M213 185 C222 175 243 170 262 182 C245 177 228 181 216 191 Z",
}

NOSES = {
    "button": ("M193 238 Q200 244 207 238", "M190 236 Q200 251 210 236 Q200 243 190 236 Z"),
    "straight": ("M204 206 C207 220 211 230 209 238 Q202 245 194 240",
                 "M204 206 C214 222 217 234 209 240 Q200 248 191 239 Q202 241 206 234 Z"),
    "wide": ("M186 236 Q190 243 196 240 Q200 246 204 240 Q210 243 214 236",
             "M184 234 Q200 254 216 234 Q200 244 184 234 Z"),
    "pointed": ("M202 208 C206 222 213 233 208 238 L195 241",
                "M202 208 C213 222 220 236 208 240 L193 244 Q205 236 203 226 Z"),
    "aquiline": ("M205 200 C214 214 210 224 212 236 Q205 246 193 240",
                 "M205 200 C221 214 217 230 212 238 Q202 248 190 239 Q205 240 206 226 Z"),
    "small": ("M196 237 Q201 241 206 237", "M193 236 Q200 247 208 236 Q200 241 193 236 Z"),
}

### Mouths ###

LIP = "#d5686c"
MOUTHS = {
    "smile": f'<path d="M180 260 Q200 277 220 260" class="mouth"/><path d="M191 273 Q200 278 209 273" class="lip"/>',
    "grin": f'<path d="M176 257 Q200 263 224 257 Q219 281 200 281 Q181 281 176 257 Z" fill="#6b2530"/>'
            '<path d="M179 259 Q200 265 221 259 Q219 268 200 269 Q181 268 179 259 Z" fill="#fff"/>'
            '<path d="M188 278 Q200 270 212 278 Q200 283 188 278 Z" fill="#d9707a"/>'
            '<path d="M176 257 Q200 263 224 257 Q219 281 200 281 Q181 281 176 257 Z" class="mouth"/>',
    "teeth": '<path d="M179 259 Q200 264 221 259 Q216 273 200 273 Q184 273 179 259 Z" fill="#fff"/>'
             '<path d="M179 259 Q200 264 221 259 Q216 273 200 273 Q184 273 179 259 Z" class="mouth"/>',
    "smirk": '<path d="M183 266 Q204 270 220 257 M220 253 Q223 257 221 261" class="mouth"/><path d="M194 274 Q202 276 209 272" class="lip"/>',
    "neutral": '<path d="M183 264 Q200 267 217 264" class="mouth"/><path d="M191 272 Q200 275 209 272" class="lip"/>',
    "full": '<path d="M180 263 Q190 256 200 260 Q210 256 220 263 Q210 277 200 277 Q190 277 180 263 Z" fill="#c4656b"/>'
            '<path d="M180 263 Q200 268 220 263" class="mouth"/><path d="M193 272 Q200 274 207 272" stroke="#e79a9c" class="line"/>',
    "tired": '<path d="M184 268 Q200 261 216 268" class="mouth"/><path d="M192 274 Q200 271 208 274" class="lip"/>',
    "hurt": '<path d="M179 262 Q200 256 221 262 L219 273 Q200 268 181 273 Z" fill="#fff"/>'
            '<path d="M190 260 L190 270 M200 259 L200 269 M210 260 L210 270" stroke="#c9b9b9" class="line"/>'
            '<path d="M179 262 Q200 256 221 262 L219 273 Q200 268 181 273 Z" class="mouth"/>',
}

### Beards ###

BEARD_AREA = ("M127 208 C131 226 140 240 156 246 C170 242 186 243 200 245 C214 243 230 242 244 246 "
              "C260 240 269 226 273 208 L290 230 L262 320 L138 320 L110 230 Z")
MOUTH_HOLE = "M178 264 Q188 253 200 256 Q212 253 222 264 Q214 281 200 281 Q186 281 178 264 Z"
BEARDS = {
    "full": (f"{BEARD_AREA} {MOUTH_HOLE}", 1),
    "stubble": (f"{BEARD_AREA} {MOUTH_HOLE}", 0.28),
    "goatee": ("M184 280 Q200 288 216 280 L222 320 L178 320 Z M178 252 Q189 243 200 248 Q211 243 222 252 "
               "Q230 268 224 284 L217 281 Q222 268 217 258 Q200 249 183 258 Q178 268 183 281 L176 284 Q170 268 178 252 Z", 1),
    "moustache": ("M200 249 C191 243 178 247 170 262 C182 258 191 258 200 256 C209 258 218 258 230 262 C222 247 209 243 200 249 Z", 1),
    "chin": ("M187 281 Q200 286 213 281 Q214 296 208 310 L192 310 Q186 296 187 281 Z", 1),
}

### Hairs ###

# Silhouettes shared by several haircuts, from the left ear to the right ear
CAP = "M121 204 C104 116 142 62 202 62 C262 62 297 118 279 204 "
CAP_FLAT = "M123 196 C108 124 148 74 201 74 C254 74 292 124 277 196 "
SIDE_R = "L274 200 C275 178 271 164 264 152 "
SIDE_L = "C129 164 125 178 126 200 Z"

LONG_BACK = ("M122 170 C96 220 108 300 92 352 C120 372 150 372 164 350 L236 350 C250 372 280 372 308 352 "
             "C292 300 304 220 278 170 C262 76 138 76 122 170 Z")
MEDIUM_BACK = "M121 150 C98 210 102 268 114 306 C140 322 260 322 286 306 C298 268 302 210 279 150 C262 70 138 70 121 150 Z"
WAVY_BACK = ("M122 160 C92 186 110 216 94 246 C78 274 104 292 92 322 C82 350 116 372 142 356 L258 356 "
             "C284 372 318 350 308 322 C296 292 322 274 306 246 C290 216 308 186 278 160 C262 76 138 76 122 160 Z")
CURLY_BLOBS = ("M112 214 C84 206 82 170 104 160 C84 134 104 98 134 104 C136 70 178 52 200 70 C222 52 264 70 266 104 "
               "C296 98 316 134 296 160 C318 170 316 206 288 214 ")

# front: hair before the face, back: hair behind the head, details: strands, shine: position of
# the light on the top of the hair
HAIRS = {
    ### Short haircuts ###
    "crew": {
        "front": CAP_FLAT + "L272 190 C272 164 266 146 252 138 C222 126 178 126 148 138 C134 146 128 164 128 190 Z",
        "details": "M150 120 L156 106 M176 112 L180 98 M202 110 L204 95 M228 113 L228 99 M250 121 L246 108",
        "shine": 0},
    "buzz": {
        "front": "M125 190 C112 124 150 80 200 80 C250 80 288 124 275 190 C273 158 262 140 244 133 C216 125 184 125 156 133 C138 140 127 158 125 190 Z",
        "flat": True},
    "side_part": {
        "front": CAP + SIDE_R + "C250 154 214 152 180 122 C172 138 150 150 136 154 " + SIDE_L,
        "details": "M180 122 C188 98 206 82 228 74 M196 128 C214 104 236 96 256 98 M216 138 C236 122 256 120 270 126 M170 128 C158 112 156 96 166 82"},
    "spiky": {
        "front": ("M122 202 C114 180 112 162 114 146 L98 138 L118 118 L108 96 L134 98 L136 70 L160 84 L174 54 L194 76 "
                  "L216 48 L226 76 L254 62 L254 90 L284 88 L276 112 L300 128 L284 146 C288 164 286 184 278 202 L273 202 "
                  "C274 178 270 164 262 154 L246 168 L238 146 L216 170 L204 144 L182 168 L172 146 L150 166 L142 150 C130 164 126 180 127 202 Z"),
        "details": "M160 84 L170 112 M194 76 L200 110 M226 76 L226 108 M134 98 L148 122 M254 90 L248 118"},
    "undercut": {
        "front": ("M130 172 C118 130 126 92 160 76 C196 54 262 58 284 98 C292 118 284 140 274 158 C262 142 240 134 212 134 "
                  "C184 134 152 140 142 150 C136 156 132 164 130 172 Z"),
        "back_front": "M125 198 C118 150 128 116 150 108 L250 108 C274 116 282 150 275 198 C272 166 262 146 244 140 L156 140 C138 146 128 166 125 198 Z",
        "details": "M150 138 C156 106 188 84 232 78 M178 132 C190 108 222 94 262 96 M212 132 C226 116 252 110 280 118"},
    "messy": {
        "front": (CAP + "L273 206 C276 184 274 172 268 160 C264 172 256 178 246 180 C248 170 246 162 240 154 C232 168 218 176 202 176 "
                  "C206 168 206 160 202 152 C190 168 174 176 158 176 C162 168 162 162 160 154 C150 160 140 168 134 180 C130 186 127 196 127 206 Z"),
        "details": "M160 154 C160 128 172 102 192 88 M202 152 C202 126 212 104 230 90 M240 154 C246 132 250 116 246 98"},
    "curly_short": {
        "front": ("M124 200 C102 190 100 160 116 150 C100 128 118 98 142 102 C146 72 182 60 202 74 C224 58 260 74 262 102 "
                  "C288 100 302 130 286 150 C300 162 298 190 276 200 C278 182 274 172 262 164 C250 172 236 168 230 156 "
                  "C220 168 202 168 196 154 C186 168 168 168 162 156 C156 168 142 170 136 164 C128 172 124 184 124 200 Z"),
        "details": ("M142 102 C132 112 134 128 148 130 M176 88 C164 98 168 116 184 116 M202 74 C210 86 206 100 194 102 M236 92 C224 98 224 116 240 120 "
                    "M262 102 C270 114 264 128 250 130 M116 150 C126 142 138 146 140 156 M286 150 C276 142 264 146 262 158 M200 130 C212 122 226 130 222 142")},
    "slick_back": {
        "front": CAP + "L275 194 C274 168 266 146 246 130 C226 120 174 120 154 130 C134 146 126 168 125 194 Z",
        "details": "M160 126 C162 104 172 84 186 72 M182 121 C184 102 190 84 200 70 M206 120 C208 102 212 86 220 74 M230 123 C234 106 238 94 242 84 M142 140 C140 116 148 98 160 86 M254 136 C260 120 260 106 258 98"},
    "mohawk": {
        "back_front": "M125 190 C112 124 150 82 200 82 C250 82 288 124 275 190 C273 158 262 140 244 133 C216 125 184 125 156 133 C138 140 127 158 125 190 Z",
        "front": "M168 142 C160 110 158 84 164 62 L176 72 L184 42 L198 62 L212 38 L220 64 L236 54 C242 84 240 112 232 142 C222 154 212 158 204 166 C196 156 178 152 168 142 Z",
        "details": "M180 140 C178 112 180 92 184 74 M200 148 C200 116 200 92 202 74 M220 140 C222 112 222 92 220 76"},
    "quiff": {
        "front": ("M125 198 C116 160 118 130 134 112 C124 84 158 50 206 52 C256 48 292 78 278 114 C288 136 284 168 275 198 "
                  "C275 170 268 152 256 144 C236 150 214 142 200 134 C180 148 158 150 144 146 C132 154 126 172 125 198 Z"),
        "details": "M144 146 C142 112 164 84 204 74 M176 146 C176 118 196 98 232 88 M214 140 C218 122 238 108 266 104"},
    "fade_curls": {
        "back_front": "M125 194 C118 146 130 112 154 106 L246 106 C270 112 282 146 275 194 C272 162 262 146 246 140 L154 140 C138 146 128 162 125 194 Z",
        "front": ("M140 146 C122 134 126 108 144 104 C142 80 172 66 188 80 C202 62 232 68 236 86 C260 82 272 104 262 120 "
                  "C270 134 258 150 244 146 C236 156 220 154 216 146 C206 156 190 154 186 146 C174 156 156 156 152 146 C148 148 144 148 140 146 Z"),
        "details": "M144 104 C152 98 164 104 162 114 M188 80 C182 90 188 102 198 102 M236 86 C226 88 222 100 230 108 M176 128 C184 120 196 124 196 134 M214 126 C222 118 234 122 234 132 M150 128 C156 122 164 126 164 134"},
    "bowl": {
        "front": CAP + "C282 182 280 172 278 166 C250 174 226 176 200 176 C174 176 150 174 122 166 C120 172 118 182 121 204 Z",
        "details": "M150 170 C146 134 156 104 178 84 M176 174 C172 134 180 102 194 80 M204 174 C206 134 206 104 206 78 M230 172 C234 134 228 104 220 82 M254 168 C258 134 248 104 236 88"},
    ### Long haircuts ###
    "long_straight": {
        "back": LONG_BACK,
        "front": ("M118 240 C96 124 142 60 202 60 C262 60 304 124 282 240 C276 246 270 238 270 226 C274 186 262 156 238 136 "
                  "C220 126 206 114 200 104 C194 114 180 126 162 136 C138 156 126 186 130 226 C130 238 124 246 118 240 Z"),
        "details": "M200 104 C198 88 200 74 202 62 M186 118 C168 124 146 146 136 176 M178 104 C156 112 134 140 128 170 M214 118 C232 124 254 146 264 176 M222 104 C244 112 266 140 272 170"},
    "long_fringe": {
        "back": LONG_BACK,
        "front": ("M118 246 C96 124 142 60 202 60 C262 60 304 124 282 246 C274 246 270 232 270 216 C272 194 270 178 266 164 "
                  "C250 172 226 175 200 175 C174 175 150 172 134 164 C130 178 128 194 130 216 C130 232 126 246 118 246 Z"),
        "details": "M150 168 C146 134 156 104 178 84 M176 173 C172 134 180 102 194 80 M204 173 C206 134 206 104 206 78 M230 171 C234 134 228 104 220 82 M252 167 C256 134 248 104 236 88"},
    "wavy": {
        "back": WAVY_BACK,
        "front": ("M116 236 C100 214 118 198 112 176 C98 108 146 58 204 60 C264 60 302 112 288 178 C284 200 300 216 284 238 "
                  "C268 222 280 202 270 184 C264 158 236 156 210 142 C188 130 178 116 174 104 C172 130 150 148 136 164 C122 188 134 214 116 236 Z"),
        "details": "M174 104 C172 88 180 74 192 64 M190 112 C206 134 246 138 266 158 M200 98 C222 112 256 118 276 146 M166 112 C160 134 140 146 128 168"},
    "bob": {
        "back": MEDIUM_BACK,
        "front": ("M112 268 C92 128 138 60 202 60 C266 60 308 128 288 268 C278 280 266 274 264 262 C274 222 274 184 262 158 "
                  "C236 160 196 148 172 116 C164 140 148 152 138 160 C126 186 126 222 136 262 C134 274 122 280 112 268 Z"),
        "details": "M172 116 C176 94 190 78 208 66 M188 128 C200 106 224 92 246 92 M212 144 C232 126 256 122 274 128 M124 250 C116 218 118 190 124 168 M276 250 C284 218 282 190 276 168"},
    "ponytail": {
        "back": "M246 84 C300 62 338 108 326 172 C320 214 332 244 316 282 C296 268 288 240 288 206 C288 160 278 132 246 122 Z",
        "front": CAP + "L275 196 C274 168 264 148 242 134 C214 124 184 126 158 140 C138 152 126 172 125 196 Z",
        "details": "M160 138 C176 108 210 88 250 86 M190 128 C206 108 232 98 262 104 M142 152 C146 116 166 90 196 74 M222 128 C238 116 256 114 272 122"},
    "pigtails": {
        "back": ("M134 116 C92 92 58 132 68 182 C74 222 60 246 74 290 C100 274 112 236 110 200 C110 172 118 150 138 140 Z "
                 "M266 116 C308 92 342 132 332 182 C326 222 340 246 326 290 C300 274 288 236 290 200 C290 172 282 150 262 140 Z"),
        "front": CAP + "L275 200 C275 172 266 156 254 148 C232 150 210 134 200 114 C190 134 168 150 146 148 C134 156 125 172 125 200 Z",
        "details": "M200 114 C198 96 200 78 202 64 M184 132 C166 132 146 128 130 118 M216 132 C234 132 254 128 270 118 M190 106 C172 104 152 98 142 92 M210 106 C228 104 248 98 258 92"},
    "bun": {
        "back": "M200 22 C230 22 248 42 244 64 C240 86 224 92 200 92 C176 92 160 86 156 64 C152 42 170 22 200 22 Z",
        "front": CAP + "L275 196 C274 164 262 144 240 132 C214 122 186 122 160 132 C138 144 126 164 125 196 Z",
        "details": "M160 132 C168 108 182 88 196 70 M240 132 C232 108 218 88 204 70 M142 146 C146 116 164 90 186 74 M258 146 C254 116 236 90 214 74 M200 124 L200 74"},
    "afro": {
        "back": "M200 26 C262 20 318 62 322 124 C342 178 316 238 272 246 L128 246 C84 238 58 178 78 124 C82 62 138 20 200 26 Z",
        "front": ("M124 214 C96 196 96 146 112 118 C130 74 170 56 202 58 C236 56 272 74 288 118 C304 146 304 196 276 214 "
                  "C278 180 268 156 246 146 C230 140 216 146 200 142 C184 146 170 140 154 146 C132 156 122 180 124 214 Z"),
        "details": "M128 120 C134 110 146 112 148 122 M160 92 C168 84 180 88 180 98 M212 88 C222 82 232 90 230 100 M250 112 C260 106 270 114 266 124 M186 120 C194 112 206 116 206 126 M118 164 C124 156 134 160 134 168 M268 156 C274 150 284 154 282 164"},
    "curly_long": {
        "back": ("M118 130 C84 134 72 172 92 192 C66 210 68 248 92 256 C72 280 88 318 118 314 C130 344 166 342 176 320 L224 320 "
                 "C234 342 270 344 282 314 C312 318 328 280 308 256 C332 248 334 210 308 192 C328 172 316 134 282 130 C268 70 132 70 118 130 Z"),
        "front": (CURLY_BLOBS + "C300 236 284 250 270 240 C280 222 276 200 270 186 C256 180 252 166 252 158 C238 166 222 158 220 146 "
                  "C206 154 188 148 184 134 C178 150 162 160 150 156 C150 170 142 182 130 186 C124 200 120 222 130 240 C116 250 100 236 112 214 Z"),
        "details": ("M134 104 C126 116 132 130 146 130 M170 82 C160 94 166 110 180 110 M200 70 C210 82 206 98 194 100 M236 88 C224 96 226 114 240 116 "
                    "M266 104 C274 116 266 130 252 130 M104 160 C116 154 126 162 122 174 M296 160 C284 154 274 162 278 174 M206 122 C216 114 230 120 228 132")},
    "braids": {
        "back": ("M122 200 C104 214 106 232 118 240 C102 250 104 268 116 274 C102 286 104 302 116 308 C104 318 108 338 122 348 C136 338 140 318 130 308 "
                 "C142 300 142 286 132 274 C144 266 144 250 134 240 C144 230 142 212 132 200 Z "
                 "M278 200 C296 214 294 232 282 240 C298 250 296 268 284 274 C298 286 296 302 284 308 C296 318 292 338 278 348 C264 338 260 318 270 308 "
                 "C258 300 258 286 268 274 C256 266 256 250 266 240 C256 230 258 212 268 200 Z"),
        "back_layer": "over",
        "front": CAP + "L275 214 C278 176 264 146 238 132 C222 124 206 112 200 98 C194 112 178 124 162 132 C136 146 122 176 125 214 Z",
        "details": "M200 98 C199 84 200 72 202 62 M184 118 C164 124 142 144 132 172 M176 100 C154 110 134 134 124 164 M216 118 C236 124 258 144 268 172 M224 100 C246 110 266 134 276 164"},
    "pixie": {
        "front": (CAP + "L276 226 C268 222 270 200 268 184 C264 168 258 158 250 152 C246 164 238 172 226 174 C194 176 164 158 154 126 "
                  "C152 148 142 164 134 176 C128 194 132 220 124 226 Z"),
        "details": "M154 126 C156 104 170 84 192 72 M172 140 C180 112 204 92 236 88 M200 160 C208 132 236 112 268 116"},
    "side_swept": {
        "back": LONG_BACK,
        "front": ("M116 252 C94 126 140 60 204 60 C266 60 306 124 284 246 C276 250 270 236 270 222 C274 194 270 172 258 156 "
                  "C214 164 172 146 158 108 C156 134 146 154 138 168 C126 192 130 224 130 240 C128 252 122 256 116 252 Z"),
        "details": "M158 108 C164 88 182 72 202 62 M176 128 C186 102 214 84 244 84 M206 148 C218 120 250 108 280 122"},
    "half_up": {
        "back": LONG_BACK + " M200 30 C224 28 240 44 238 62 C236 78 220 86 200 86 C180 86 164 78 162 62 C160 44 176 28 200 30 Z",
        "front": ("M118 244 C96 124 142 62 202 62 C262 62 304 124 282 244 C274 246 268 232 270 216 C274 180 260 150 238 138 "
                  "C212 130 188 130 162 138 C140 150 126 180 130 216 C132 232 126 246 118 244 Z"),
        "details": "M162 138 C168 112 182 88 198 72 M238 138 C232 112 218 88 202 72 M140 156 C144 120 162 94 186 76 M260 156 C256 120 238 94 214 76"},
}

### Clothes ###

SHOULDERS = "M158 318 C128 332 84 336 66 358 C54 374 50 392 48 404 L352 404 C350 392 346 374 334 358 C316 336 272 332 242 318 "
CLOTHES = {
    # primary: main fabric, secondary: details
    "tshirt": (SHOULDERS + "C236 352 164 352 158 318 Z",
               "M158 318 C164 352 236 352 242 318 L251 322 C242 364 158 364 149 322 Z",
               "M98 404 C96 388 94 378 92 370 M302 404 C304 388 306 378 308 370"),
    "vneck": (SHOULDERS + "L200 374 Z",
              "M158 318 L200 374 L242 318 L253 323 L200 390 L147 323 Z M48 404 C50 392 54 374 66 358 L82 350 C76 368 72 388 72 404 Z M352 404 C350 392 346 374 334 358 L318 350 C324 368 328 388 328 404 Z",
              "M100 404 C98 388 96 376 94 368 M300 404 C302 388 304 376 306 368"),
    "tracksuit": (SHOULDERS + "C232 340 168 340 158 318 Z",
                  "M150 306 C150 328 170 350 197 356 L197 404 L203 404 L203 356 C230 350 250 328 250 306 L262 322 C258 346 232 366 212 372 L188 372 C168 366 142 346 138 322 Z "
                  "M92 341 L104 338 C92 356 84 380 82 404 L70 404 C72 378 80 358 92 341 Z M308 341 L296 338 C308 356 316 380 318 404 L330 404 C328 378 320 358 308 341 Z",
                  "M118 404 C118 388 120 376 124 366 M282 404 C282 388 280 376 276 366"),
    "tank": ("M146 324 L122 332 C126 360 116 382 104 404 L296 404 C284 382 274 360 278 332 L254 324 C248 372 152 372 146 324 Z",
             "M146 324 C152 372 248 372 254 324 L246 321 C238 360 162 360 154 321 Z M122 332 C126 360 116 382 104 404 L114 404 C126 382 134 360 131 329 Z M278 332 C274 360 284 382 296 404 L286 404 C274 382 266 360 269 329 Z",
             ""),
    "hoodie": (SHOULDERS + "C240 352 160 352 158 318 Z",
               "M152 304 C130 314 126 344 152 362 C170 376 188 380 200 380 C212 380 230 376 248 362 C274 344 270 314 248 304 C250 336 226 354 200 354 C174 354 150 336 152 304 Z",
               "M182 376 L180 404 M218 376 L220 404 M92 404 C92 388 92 378 88 368 M308 404 C308 388 308 378 312 368"),
    "polo": (SHOULDERS + "L200 366 Z",
             "M158 312 L148 324 L178 366 L200 348 L222 366 L252 324 L242 312 L200 346 Z M194 352 L206 352 L206 404 L194 404 Z",
             "M98 404 C96 388 94 378 92 370 M302 404 C304 388 306 378 308 370"),
}

### Accessories in full color ###

EXTRAS = {
    "headband": '<path d="M122 160 C140 126 260 126 278 160 L277 136 C258 104 142 104 123 136 Z" fill="GRAY"/>'
                '<path d="M123 144 C142 112 258 112 277 144" stroke="#d8d8d8" stroke-width="4" fill="none"/>'
                '<path d="M122 160 C140 126 260 126 278 160 L277 136 C258 104 142 104 123 136 Z" fill="none" stroke="#383838" stroke-width="3"/>',
}
COLOR_EXTRAS = {
    "glasses_round": '<g fill="#cfe8ff" fill-opacity=".22" stroke="#2b2f3a" stroke-width="4.5"><circle cx="163" cy="207" r="25"/><circle cx="237" cy="207" r="25"/></g>'
                     '<path d="M188 205 Q200 197 212 205 M138 203 L122 199 M262 203 L278 199" stroke="#2b2f3a" stroke-width="4.5" fill="none"/>'
                     '<path d="M150 197 L158 189 M224 197 L232 189" stroke="#fff" stroke-opacity=".7" stroke-width="4"/>',
    "glasses_square": '<g fill="#cfe8ff" fill-opacity=".2" stroke="#7a2230" stroke-width="5"><rect x="136" y="189" width="52" height="36" rx="9"/><rect x="212" y="189" width="52" height="36" rx="9"/></g>'
                      '<path d="M188 203 Q200 197 212 203 M136 201 L122 198 M264 201 L278 198" stroke="#7a2230" stroke-width="5" fill="none"/>',
    "earrings": '<g fill="none" stroke="#f0c04a" stroke-width="3.5"><circle cx="119" cy="238" r="7"/><circle cx="281" cy="238" r="7"/></g>',
    "studs": '<g fill="#f4f7ff" stroke="#8fa3c0" stroke-width="1.5"><circle cx="118" cy="229" r="4"/><circle cx="282" cy="229" r="4"/></g>',
    "plaster": '<g transform="rotate(-18 246 238)"><rect x="228" y="230" width="38" height="16" rx="7" fill="#f3d3a5" stroke="#b98a56" stroke-width="2"/>'
               '<rect x="241" y="231" width="12" height="14" fill="#e0b27c"/></g>',
    "bandage": '<path d="M122 158 C150 118 244 112 278 148 L277 122 C246 88 146 94 123 132 Z" fill="#f7f3ea" stroke="#a59c8a" stroke-width="3"/>'
               '<path d="M124 146 C150 108 246 102 277 136 M150 120 L176 100 M206 106 L236 96" stroke="#d3cab8" stroke-width="3" fill="none"/>'
               '<path d="M228 116 l12 0 m-6 -6 l0 12" stroke="#d4434b" stroke-width="5"/>',
    "sweat": '<path d="M262 150 C256 162 252 168 252 174 C252 181 257 185 262 185 C267 185 272 181 272 174 C272 168 268 162 262 150 Z" fill="#8fd6f5" stroke="#3f8fb5" stroke-width="2.5"/>'
             '<path d="M257 175 Q258 180 262 181" stroke="#fff" stroke-width="2.5" fill="none"/>',
}
# Marks of the skin, colored with the color of the skin
SKIN_EXTRAS = {
    "freckles": "".join(
        f'<circle cx="{200 + sign * x}" cy="{y}" r="{r}" fill="{DARK}" fill-opacity=".55"/>'
        for sign in (-1, 1)
        for x, y, r in [(26, 233, 1.9), (34, 228, 2.2), (42, 234, 2), (49, 229, 1.8), (36, 239, 1.7), (17, 228, 1.7)]),
    "mole": f'<circle cx="225" cy="252" r="2.8" fill="{LINE}"/>',
    "scar": f'<path d="M248 164 L257 192" stroke="{LIGHT}" stroke-width="5"/><path d="M251 164 L260 192" stroke="{DARK}" stroke-width="1.5"/>',
    "eye_bags": f'<g fill="none" stroke="{DARK}" stroke-opacity=".6" stroke-width="3"><path d="M146 223 Q163 233 180 223 M220 223 Q237 233 254 223"/>'
                f'</g><g fill="{SHADOW}" fill-opacity=".4"><path d="M146 219 Q163 236 182 219 Q163 226 146 219 Z M218 219 Q237 236 254 219 Q237 226 218 219 Z"/></g>',
    "age_lines": f'<g fill="none" stroke="{SHADOW}" stroke-width="2.6"><path d="M174 246 Q168 256 170 264 M226 246 Q232 256 230 264 '
                 'M174 156 Q200 151 226 156 M182 146 Q200 142 218 146 M138 212 L131 209 M139 217 L132 218 M262 212 L269 209 M261 217 L268 218"/></g>',
}

### Export ###

# Names of the attributes in SVG and in the exported file
STYLES = {
    "fill": "fill", "fill-opacity": "fillOpacity", "fill-rule": "fillRule", "stroke": "stroke",
    "stroke-width": "strokeWidth", "stroke-opacity": "strokeOpacity", "transform": "transform"}
CLASSES = {
    "mouth": {"fill": "none", "stroke": "#6b2430", "strokeWidth": 3.6},
    "lip": {"fill": "none", "stroke": LIP, "strokeWidth": 3, "strokeOpacity": 0.55},
    "line": {"fill": "none", "strokeWidth": 2}}
# Layers already drawn
LAYERS: dict[str, dict] = {}

#################
### Functions ###
#################


def mirror_path(path: str) -> str:
    """
    Get the reflection of a path compared to the middle of the face.

    Parameters
    ----------
    path : str
        Path in SVG, with absolute coordinates.
    """
    result, command, index = [], "", 0
    for token in re.findall(r"[A-Za-z]|-?[\d.]+", path):
        if token.isalpha():
            command, index = token, 0
            result.append(token)
            continue
        value = float(token)
        if command == "A":
            # Radiuses, rotation, flags, then position
            position = index % 7
            value = 1 - value if position == 4 else SIZE - value if position == 5 else value
        elif command in "MLCQ":
            value = SIZE - value if index % 2 == 0 else value
        else:
            raise ValueError(f"The command {command} cannot be reflected.")
        result.append(f"{value:g}")
        index += 1
    return " ".join(result)


def get_path(shape: ElementTree.Element) -> str:
    """
    Convert a circle, an ellipse or a rectangle into a path.
    """
    get = lambda name, default=0: float(shape.get(name, default))
    if shape.tag == "path":
        return shape.get("d")
    if shape.tag in ("circle", "ellipse"):
        x, y = get("cx"), get("cy")
        width, height = (get("r"), get("r")) if shape.tag == "circle" else (get("rx"), get("ry"))
        return (f"M{x - width:g} {y:g} A{width:g} {height:g} 0 1 1 {x + width:g} {y:g} "
                f"A{width:g} {height:g} 0 1 1 {x - width:g} {y:g} Z")
    x, y, width, height, r = [get(name) for name in ("x", "y", "width", "height", "rx")]
    return (f"M{x + r:g} {y:g} L{x + width - r:g} {y:g} Q{x + width:g} {y:g} {x + width:g} {y + r:g} "
            f"L{x + width:g} {y + height - r:g} Q{x + width:g} {y + height:g} {x + width - r:g} {y + height:g} "
            f"L{x + r:g} {y + height:g} Q{x:g} {y + height:g} {x:g} {y + height - r:g} "
            f"L{x:g} {y + r:g} Q{x:g} {y:g} {x + r:g} {y:g} Z")


def get_shapes(element: ElementTree.Element, inherited: dict, clips: dict[str, str]) -> list[dict]:
    """
    Convert a group into a list of paths with their style.

    Parameters
    ----------
    element : ElementTree.Element
        Group to convert.
    inherited : dict
        Style of the parents.
    clips : dict[str, str]
        Paths used to cut the shapes, for each id.
    """
    shapes = []
    for child in element:
        if child.tag == "clipPath":
            clips[child.get("id")] = child[0].get("d")
            continue
        style = dict(inherited)
        style.update(CLASSES.get(child.get("class"), {}))
        for name, key in STYLES.items():
            if child.get(name) is not None:
                value = child.get(name)
                style[key] = value if key in ("fill", "stroke", "fillRule", "transform") else float(value)
        if child.get("clip-path") is not None:
            style["clip"] = clips[child.get("clip-path")[5:-1]]
        if child.tag == "g":
            shapes += get_shapes(element=child, inherited=style, clips=clips)
        else:
            shapes.append({"d": get_path(child), **style})
    return shapes


def export(name: str, content: str, gray: bool = True) -> None:
    """
    Add a layer to the exported file.

    Parameters
    ----------
    name : str
        Id of the layer.
    content : str
        Shapes to draw, in SVG.
    gray : bool, optional (default is True)
        Whether the layer is in gray levels and will be colored by the generator.
    """
    shapes = get_shapes(
        element=ElementTree.fromstring(f"<svg>{content}</svg>"), inherited={}, clips={})
    LAYERS[name] = {"isGray": gray, "shapes": [
        {key: value for key, value in shape.items() if value not in ("none", "")}
        for shape in shapes if shape["d"] != ""]}


def mirror(content: str) -> str:
    """
    Draw shapes on the two sides of the face.

    Parameters
    ----------
    content : str
        Shapes of one side, in SVG.
    """
    group = ElementTree.fromstring(f"<g>{content}</g>")
    for shape in group.iter():
        if shape.tag in ("path", "circle", "ellipse"):
            path = get_path(shape)
            if path != "":
                shape.set("d", f"{path} {mirror_path(path)}")
            shape.tag = "path"
    return ElementTree.tostring(group, encoding="unicode")


def clip(clip_id: str, path: str, content: str) -> str:
    """
    Draw shapes only inside a path.
    """
    return (f'<clipPath id="{clip_id}"><path d="{path}" clip-rule="evenodd"/></clipPath>'
            f'<g clip-path="url(#{clip_id})">{content}</g>')


def draw_hair(path: str, details: str, shine: bool, is_back: bool = False) -> str:
    """
    Draw a group of hair with its volume, its strands and its outline.
    """
    base = SHADOW if is_back else BASE
    volume = f'<path d="{path}" fill="{base}"/>'
    content = ""
    if not is_back:
        # Shadow on the right and on the bottom, light on the top left
        content += (
            f'<path d="M290 40 C250 90 262 160 236 230 L420 260 L420 40 Z" fill="{SHADOW}" fill-opacity=".55"/>'
            f'<path d="M100 150 C130 178 270 178 300 150 L300 300 L100 300 Z" fill="{SHADOW}" fill-opacity=".35"/>')
        if shine:
            content += (
                f'<path d="M132 128 C146 96 172 82 196 80 L190 90 L206 82 L204 94 L226 86 C232 88 238 92 242 96 L230 100 '
                f'L222 98 L216 108 L204 100 L194 110 L186 100 L172 114 L166 108 L152 126 L148 118 Z" fill="{SHINE}" fill-opacity=".5"/>')
    else:
        content += (
            f'<path d="M150 200 L144 380 M124 220 L118 380 M176 260 L172 380 M250 200 L256 380 M276 220 L282 380 M224 260 L228 380" '
            f'stroke="{DARK}" stroke-width="5" stroke-opacity=".6" fill="none"/>')
    content += (
        f'<path d="{details}" fill="none" stroke="{DARK}" stroke-width="3.4" stroke-opacity=".8"/>'
        f'<path d="{details}" fill="none" stroke="{LIGHT}" stroke-width="2.4" stroke-opacity=".55" transform="translate(-4 1)"/>')
    outline = f'<path d="{path}" fill="none" stroke="{LINE}" stroke-width="3.4"/>'
    return volume + clip("hair_back" if is_back else "hair", path, content) + outline


def export_heads() -> None:
    for name, jaw in HEADS.items():
        path = CRANIUM + jaw
        ears = mirror(
            f'<path d="M272 190 C286 180 294 194 290 210 C287 226 279 234 271 230 Z" fill="{BASE}" stroke="{DARK}" stroke-width="3"/>'
            f'<path d="M278 198 C285 196 285 208 279 218" fill="none" stroke="{SHADOW}" stroke-width="3"/>')
        shades = (
            f'<path d="M262 90 C262 190 268 250 196 304 L300 320 L300 90 Z" fill="{SHADOW}" fill-opacity=".32"/>'
            f'<path d="M150 118 C140 134 136 160 138 178 C150 150 166 132 188 122 C176 112 160 110 150 118 Z" fill="{LIGHT}" fill-opacity=".35"/>'
            f'<ellipse cx="158" cy="236" rx="17" ry="9" fill="{LIGHT}" fill-opacity=".25"/>')
        export(f"head/{name}", (
            f'{ears}<path d="{path}" fill="{BASE}"/>{clip("head", path, shades)}'
            f'<path d="{path}" fill="none" stroke="{DARK}" stroke-width="3"/>'))
    neck = "M166 270 C168 300 166 314 142 326 C120 336 90 340 72 362 L60 404 L340 404 L328 362 C310 340 280 336 258 326 C234 314 232 300 234 270 Z"
    export("body/neck", (
        f'<path d="{neck}" fill="{BASE}"/>'
        + clip("neck", neck, (
            f'<path d="M140 262 L260 262 L240 312 Q200 336 162 306 Z" fill="{SHADOW}" fill-opacity=".8"/>'
            f'<path d="M150 344 Q176 346 192 358 M250 344 Q224 346 208 358" stroke="{SHADOW}" stroke-width="4" fill="none"/>'))
        + f'<path d="{neck}" fill="none" stroke="{DARK}" stroke-width="3"/>'))


def export_face_parts() -> None:
    for name, (shape, lid, crease, radius) in EYES.items():
        white = (
            f'<path d="{shape}" fill="#fbfbff"/>'
            + clip("eye", shape, '<path d="M210 186 L264 186 L264 199 Q237 192 210 203 Z" fill="#b9bfd4" fill-opacity=".75"/>'))
        export(f"eye/{name}_white", mirror(white), gray=False)
        iris = clip("eye", shape, (
            f'<circle cx="237" cy="206" r="{radius}" fill="{BASE}"/>'
            f'<path d="M{237 - radius} 206 A{radius} {radius} 0 0 1 {237 + radius} 206 Z" fill="{DARK}" fill-opacity=".8"/>'
            f'<ellipse cx="237" cy="{206 + radius * 0.55}" rx="{radius * 0.55}" ry="{radius * 0.32}" fill="{SHINE}"/>'
            f'<circle cx="237" cy="206" r="{radius}" fill="none" stroke="{LINE}" stroke-width="2.2"/>'
            f'<circle cx="237" cy="206" r="{radius * 0.45}" fill="#080808"/>'))
        export(f"eye/{name}_iris", mirror(iris))
        lines = f'<path d="{lid}" fill="none" stroke="#33211f" stroke-width="5"/>'
        if crease:
            lines += f'<path d="{crease}" fill="none" stroke="#33211f" stroke-opacity=".38" stroke-width="2.2"/>'
        lights = "".join(
            f'<circle cx="{x - 3.5}" cy="201.5" r="3.3" fill="#fff"/><circle cx="{x + 4}" cy="210" r="1.6" fill="#fff" fill-opacity=".8"/>'
            for x in (163, 237))
        export(f"eye/{name}_line", mirror(lines) + lights, gray=False)
    # States of the eyes
    export("eye/lashes", mirror(f'<path d="{LASHES}" fill="none" stroke="#33211f" stroke-width="3"/>'), gray=False)
    export("eye/eyelid", mirror(
        f'<path d="M212 212 C216 186 256 182 263 204 L257 206 Q237 200 217 209 Z" fill="{BASE}"/>'
        f'<path d="M214 210 Q237 200 261 206" fill="none" stroke="{LINE}" stroke-width="4.5"/>'))
    export("eye/closed", mirror(
        f'<path d="M212 212 C212 182 262 180 264 208 C258 224 222 226 212 212 Z" fill="{BASE}"/>'
        f'<path d="M222 200 L246 208 L222 216" fill="none" stroke="{LINE}" stroke-width="4.5"/>'))
    for name, shape in EYEBROWS.items():
        export(f"eyebrow/{name}", mirror(f'<path d="{shape}" fill="{SHADOW}" stroke="{SHADOW}" stroke-width="2"/>'))
    for name, (line, shadow) in NOSES.items():
        export(f"nose/{name}", (
            f'<path d="{shadow}" fill="{SHADOW}" fill-opacity=".5"/>'
            f'<path d="{line}" fill="none" stroke="{DARK}" stroke-width="3"/>'))
    for name, content in MOUTHS.items():
        export(f"mouth/{name}", content, gray=False)
    # The generator replaces this color by a gradient
    export("mouth/blush", "".join(
        f'<ellipse cx="{x}" cy="238" rx="25" ry="16" fill="blush"/>' for x in (150, 250)), gray=False)
    for name, (shape, opacity) in BEARDS.items():
        content = f'<path d="{shape}" fill="{SHADOW if opacity == 1 else DARK}" fill-opacity="{opacity}" fill-rule="evenodd"/>'
        if name == "full":
            content += (f'<path d="M150 262 Q156 284 172 296 M250 262 Q244 284 228 296 M190 288 L192 302 M210 288 L208 302" fill="none" '
                        f'stroke="{DARK}" stroke-width="3" stroke-opacity=".7"/>')
        export(f"beard/{name}", content)


def export_hairs() -> None:
    for name, hair in HAIRS.items():
        details = hair.get("details", "")
        if hair.get("flat"):
            front = f'<path d="{hair["front"]}" fill="{SHADOW}" fill-opacity=".78"/>'
        else:
            front = draw_hair(hair["front"], details, shine=hair.get("shine", 1))
        if "back_front" in hair:
            front = f'<path d="{hair["back_front"]}" fill="{SHADOW}" fill-opacity=".8"/>' + front
        export(f"hair/{name}_front", front)
        if "back" in hair:
            # Some hair fall before the shoulders
            layer = hair.get("back_layer", "back")
            export(f"hair/{name}_{layer}", draw_hair(hair["back"], "", shine=False, is_back=True))


def export_clothes() -> None:
    for name, (primary, secondary, folds) in CLOTHES.items():
        shades = (
            f'<path d="M270 320 C262 360 270 390 262 410 L380 410 L380 320 Z" fill="{SHADOW}" fill-opacity=".5"/>'
            f'<path d="M70 372 Q90 344 130 340 Q96 356 84 388 Z" fill="{LIGHT}" fill-opacity=".5"/>'
            f'<path d="{folds}" fill="none" stroke="{DARK}" stroke-width="3.4" stroke-opacity=".8"/>')
        export(f"body/{name}_primary", (
            f'<path d="{primary}" fill="{BASE}"/>{clip("cloth", primary, shades)}'
            f'<path d="{primary}" fill="none" stroke="{LINE}" stroke-width="3.4"/>'))
        export(f"body/{name}_secondary", (
            f'<path d="{secondary}" fill="{BASE}" stroke="{LINE}" stroke-width="2.6"/>'))


def export_extras() -> None:
    for name, content in EXTRAS.items():
        export(f"extra/{name}", content.replace("GRAY", BASE))
    for name, content in SKIN_EXTRAS.items():
        export(f"extra/{name}", content)
    for name, content in COLOR_EXTRAS.items():
        export(f"extra/{name}", content, gray=False)

#################
### Execution ###
#################


if __name__ == "__main__":
    export_heads()
    export_face_parts()
    export_hairs()
    export_clothes()
    export_extras()
    with open(PATH_EXPORT, "w", encoding="utf-8") as file:
        json.dump(LAYERS, file, separators=(",", ":"))
        file.write("\n")
