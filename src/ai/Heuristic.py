class Heuristic:
    def __init__(self, heuristic_type=1):
        if heuristic_type not in (1, 2):
            raise ValueError("Heuristic_type must be 1 or 2")
        self.heuristic_type = heuristic_type

    #common methods for both heuristics
    def get_all_lines(self, board):
        grid = board.grid
        size = board.size
        lines = []

        if size >= 6:
            for r in range(size):
                lines.append(grid[r])
            for c in range(size):
                lines.append([grid[r][c] for r in range(size)])

        for c in range(size - 5):
            r, col = 0, c
            line = []
            while r < size and col < size:
                line.append(grid[r][col])
                r += 1
                col += 1
            lines.append(line)

        for r in range(1, size - 5):
            row, c = r, 0
            line = []
            while row < size and c < size:
                line.append(grid[row][c])
                row += 1
                c += 1
            lines.append(line)

        for c in range(5, size):
            r, col = 0, c
            line = []
            while r < size and col >= 0:
                line.append(grid[r][col])
                r += 1
                col -= 1
            lines.append(line)

        for r in range(1, size - 5):
            row, c = r, size - 1
            line = []
            while row < size and c >= 0:
                line.append(grid[row][c])
                row += 1
                c -= 1
            lines.append(line)

        return lines
    
    #Heuristic 1 methods
    def analyze_line(self, line, player):
        count = 0
        start = None
        end = None
        patterns = []

        for index, cell in enumerate(line):
            if cell == player:
                if count == 0:
                    start = index
                count += 1
                end = index
            else:
                if count > 0:
                    empty_left = start > 0 and line[start - 1] == 0
                    empty_right = end < len(line) - 1 and line[end + 1] == 0
                    patterns.append((count, empty_left, empty_right))
                count = 0

        if count > 0:
            empty_left = start > 0 and line[start - 1] == 0
            empty_right = end < len(line) - 1 and line[end + 1] == 0

            patterns.append((count, empty_left, empty_right))

        return patterns


    def detect_5orm_pattern(self, line, player):
        patterns = {}
        opponent = 2 if player == 1 else 1
        window_size = 6

        for i in range(len(line) - window_size + 1):
            window = line[i:i + window_size]

            player_count = window.count(player)
            opponent_count = window.count(opponent)
            empty_count = window.count(0)

            if opponent_count == 0 and player_count >= 2 and empty_count > 0:
                positions = tuple(
                    i + index
                    for index, cell in enumerate(window)
                    if cell == player
                )

                has_gap = positions[-1] - positions[0] + 1 > player_count

                if has_gap:
                    patterns[positions] = (player_count, empty_count)

        return list(patterns.values())


    def get_5orm_pattern_score(self, line, player):
        patterns = self.detect_5orm_pattern(line, player)

        scores = {
            2: 50,
            3: 500,
            4: 35000,
            5: 300000
        }

        score = 0

        for player_count, empty_count in patterns:
            score += scores.get(player_count, 0)

        return score


    def get_line_score(self, line, player):
        patterns = self.analyze_line(line, player)
        score = 0

        scores = {
            1: 10,
            2: 100,
            3: 1000,
            4: 45000,
            5: 400000,
            6: 1000000
        }

        for count, empty_left, empty_right in patterns:
            if count >= 6:
                score += scores[6]
            elif empty_left and empty_right:
                score += scores[count]
            elif empty_left or empty_right:
                score += scores[count] / (2 if count == 5 else 5)

        score += self.get_5orm_pattern_score(line, player)

        return score

    
    

    def evaluate_heuristic_1(self, board, ai_id):
        opponent_id = 2 if ai_id == 1 else 1

        lines = self.get_all_lines(board)

        ai_score = sum(self.get_line_score(line, ai_id) for line in lines)

        opponent_score = sum(self.get_line_score(line, opponent_id) for line in lines)

        # Positive score --> ai has the advantage
        # Negative score --> human has the advantage
        # zero --> both are equal
        OPP_WEIGHT = 2.2
        return ai_score - (OPP_WEIGHT * opponent_score)

    #Heuristic 2 methods
    def window_threat_score(self, window, player, opponent):
        opp_count = window.count(opponent)
        if opp_count > 0:
            return 0
        
        p_count = window.count(player)
        if p_count == 0:
            return 0

        threat_table = {
            1: 5,
            2: 60,
            3: 800,
            4: 40000,
            5: 350000,
            6: 10000000
        }

        return threat_table.get(p_count, 0)

    def positional_bonus(self, board, player):
        size = board.size
        center = (size - 1) / 2.0
        bonus = 0.0
        for r in range(size):
            for c in range(size):
                if board.grid[r][c] == player:
                    dist = abs(r - center) + abs(c - center)
                    bonus += max(0.0, (size - dist))
        return bonus

    def evaluate_heuristic_2(self, board, ai_id):
        opponent_id = 2 if ai_id == 1 else 1
        lines = self.get_all_lines(board)

        ai_window_score = 0
        opp_window_score = 0

        for line in lines:
            if len(line) < 6:
                continue
            for i in range(len(line) - 5):
                window = line[i:i + 6]
                ai_window_score += self.window_threat_score(window, ai_id, opponent_id)
                opp_window_score += self.window_threat_score(window, opponent_id, ai_id)

        ai_pos = self.positional_bonus(board, ai_id)
        opp_pos = self.positional_bonus(board, opponent_id)

        return (ai_window_score - 2.0 * opp_window_score) + (ai_pos - opp_pos)

    def evaluate_board(self, board, ai_id):
        if self.heuristic_type == 1:
            return self.evaluate_heuristic_1(board, ai_id)
        return self.evaluate_heuristic_2(board, ai_id)
        