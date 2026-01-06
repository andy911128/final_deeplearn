import React from 'react';
import {
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Grid,
  Typography,
  Box,
  Chip
} from '@mui/material';
import {
  MenuBook as ChineseIcon,
  Language as EnglishIcon,
  Calculate as MathIcon,
  Public as SocialIcon,
  Science as ScienceIcon
} from '@mui/icons-material';

const SubjectSelector = ({ 
  currentSubject, 
  currentLevel, 
  onSubjectChange,
  subjects = {} // 默認為空對象
}) => {
  // 默認學科配置（如果 API 未提供）
  const defaultSubjects = {
    chinese: { name: '國文', description: '文學、語法、寫作' },
    english: { name: '英文', description: '語法、詞彙、閱讀、寫作' },
    math: { name: '數學', description: '代數、幾何、統計' },
    social: { name: '社會', description: '歷史、地理、公民' },
    science: { name: '自然', description: '物理、化學、生物' }
  };

  // 默認程度配置
  const defaultLevels = {
    elementary: { name: '國小', description: '基礎概念學習' },
    junior: { name: '國中', description: '進階概念理解' },
    senior: { name: '高中', description: '深度概念掌握' }
  };

  // 使用傳入的 subjects 或默認配置
  const availableSubjects = Object.keys(subjects).length > 0 ? subjects : defaultSubjects;
  const availableLevels = defaultLevels;

  // 學科圖標映射
  const subjectIcons = {
    chinese: <ChineseIcon />,
    english: <EnglishIcon />,
    math: <MathIcon />,
    social: <SocialIcon />,
    science: <ScienceIcon />
  };

  // 處理學科變更
  const handleSubjectChange = (event) => {
    const newSubject = event.target.value;
    onSubjectChange(newSubject, currentLevel);
  };

  // 處理程度變更
  const handleLevelChange = (event) => {
    const newLevel = event.target.value;
    onSubjectChange(currentSubject, newLevel);
  };

  // 獲取當前選擇的信息
  const currentSubjectInfo = availableSubjects[currentSubject] || { name: currentSubject, description: '' };
  const currentLevelInfo = availableLevels[currentLevel] || { name: currentLevel, description: '' };

  return (
    <Box>
      <Grid container spacing={3}>
        {/* 學科選擇 */}
        <Grid item xs={12} md={6}>
          <FormControl fullWidth variant="outlined">
            <InputLabel id="subject-select-label">選擇學科</InputLabel>
            <Select
              labelId="subject-select-label"
              value={currentSubject}
              onChange={handleSubjectChange}
              label="選擇學科"
            >
              {Object.entries(availableSubjects).map(([key, subject]) => (
                <MenuItem key={key} value={key}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    {subjectIcons[key]}
                    <Box>
                      <Typography variant="body1">{subject.name}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {subject.description}
                      </Typography>
                    </Box>
                  </Box>
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Grid>

        {/* 程度選擇 */}
        <Grid item xs={12} md={6}>
          <FormControl fullWidth variant="outlined">
            <InputLabel id="level-select-label">選擇程度</InputLabel>
            <Select
              labelId="level-select-label"
              value={currentLevel}
              onChange={handleLevelChange}
              label="選擇程度"
            >
              {Object.entries(availableLevels).map(([key, level]) => (
                <MenuItem key={key} value={key}>
                  <Box>
                    <Typography variant="body1">{level.name}</Typography>
                    <Typography variant="caption" color="text.secondary">
                      {level.description}
                    </Typography>
                  </Box>
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Grid>
      </Grid>

      {/* 當前選擇顯示 */}
      <Box sx={{ mt: 2, display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
        <Typography variant="body2" color="text.secondary">
          當前選擇：
        </Typography>
        <Chip 
          icon={subjectIcons[currentSubject]}
          label={`${currentSubjectInfo.name}`}
          color="primary"
          variant="outlined"
        />
        <Chip 
          label={`${currentLevelInfo.name}`}
          color="secondary"
          variant="outlined"
        />
      </Box>

      {/* 學科描述 */}
      {currentSubjectInfo.description && (
        <Box sx={{ mt: 2, p: 2, bgcolor: 'background.paper', borderRadius: 1, border: '1px solid', borderColor: 'divider' }}>
          <Typography variant="body2" color="text.secondary">
             {currentSubjectInfo.name}：{currentSubjectInfo.description}
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
             程度：{currentLevelInfo.description}
          </Typography>
        </Box>
      )}
    </Box>
  );
};

export default SubjectSelector;